"""Fetch public upstream OSS activity via GitHub GraphQL and update profile assets."""

from __future__ import annotations

import json
import os
import re
import statistics
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

LOGIN = "danyshs"
GRAPHQL_URL = "https://api.github.com/graphql"
MAX_PAGES = 10
HTTP_TIMEOUT_S = 20
BAR_WIDTH_PX = 792
BAR_MIN_SEG_PX = 6
TITLE_MAX_LEN = 64
SHORT_REF_MAX_LEN = 22
OLDEST_REF_MAX_LEN = 18
HERO_LIMIT = 6
MAX_CHERRY_PICK_REPOS = 25

MARKER_START = "<!-- oss-ledger:start -->"
MARKER_END = "<!-- oss-ledger:end -->"

KNOWN_BOT_LOGINS = frozenset(
    {"vercel", "dependabot", "github-actions", "codecov", "renovate", "mergify"}
)

# Effectively co-owned repos excluded from upstream totals and logged in drops.json.
EXEMPT_REPOS = frozenset({"golemh/openmanic"})

# Landed PRs ("owner/repo#number") pinned to the top of Latest landed, in order.
# Example:
# PINNED_WINS: tuple[str, ...] = (
#     "HansKristian-Work/vkd3d-proton#3591",
# )
PINNED_WINS: tuple[str, ...] = ()

PRS_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    pullRequests(first: 100, after: $cursor, orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        title
        url
        state
        isDraft
        createdAt
        mergedAt
        closedAt
        author { login }
        repository {
          nameWithOwner
          isPrivate
          owner { login }
        }
        timelineItems(last: 5, itemTypes: [CLOSED_EVENT]) {
          nodes {
            ... on ClosedEvent {
              actor { login }
              createdAt
            }
          }
        }
        comments(first: 20) {
          nodes {
            author { login __typename }
          }
        }
        reviews(first: 20) {
          nodes {
            author { login __typename }
          }
        }
        commits(first: 20) {
          nodes {
            commit { oid messageHeadline authoredDate }
          }
        }
      }
    }
  }
}
"""

USER_ID_QUERY = """
query($login: String!) {
  user(login: $login) {
    id
  }
}
"""

REPO_HISTORY_QUERY = """
query($owner: String!, $name: String!, $uid: ID!) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef {
      target {
        ... on Commit {
          history(first: 50, author: { id: $uid }) {
            nodes {
              oid
              abbreviatedOid
              messageHeadline
              authoredDate
              committedDate
              url
            }
          }
        }
      }
    }
  }
}
"""

ISSUES_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    issues(first: 100, after: $cursor, orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        title
        url
        state
        createdAt
        closedAt
        repository {
          nameWithOwner
          isPrivate
          owner { login }
        }
      }
    }
  }
}
"""

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "header_bg": "#161b22",
        "border": "#30363d",
        "divider": "#21262d",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "green": "#3fb950",
        "amber": "#d29922",
        "red": "#f85149",
        "track": "#21262d",
    },
    "light": {
        "bg": "#ffffff",
        "header_bg": "#f6f8fa",
        "border": "#d0d7de",
        "divider": "#d8dee4",
        "text": "#1f2328",
        "muted": "#59636e",
        "green": "#1a7f37",
        "amber": "#9a6700",
        "red": "#cf222e",
        "track": "#eaeef2",
    },
}


@dataclass(frozen=True)
class PrRecord:
    repo: str
    number: int
    title: str
    url: str
    state: str
    created_at: str
    merged_at: str | None = None
    closed_at: str | None = None
    closed_by: str | None = None
    merge_hours: float | None = None
    is_draft: bool = False
    cherry_picked_sha: str | None = None
    cherry_picked_url: str | None = None


@dataclass(frozen=True)
class IssueRecord:
    repo: str
    number: int
    title: str
    url: str
    state: str
    created_at: str
    closed_at: str | None = None


@dataclass(frozen=True)
class OssSummary:
    merged_count: int
    open_count: int
    declined_count: int
    dropped_count: int
    total_prs: int
    external_repos_total: int
    external_repos_merged: int
    open_repos_count: int
    median_merge_label: str
    oldest_open_date: str
    oldest_open_ref: str
    latest_declined_ref: str
    latest_activity_date: str
    issues_total: int
    issues_open: int
    cherry_picked_count: int = 0


@dataclass(frozen=True)
class ClassifiedOss:
    merged: list[PrRecord]
    open_prs: list[PrRecord]
    declined: list[PrRecord]
    drops: list[dict[str, Any]]
    issues: list[IssueRecord]
    summary: OssSummary


def resolve_token() -> str:
    env_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if env_token:
        return env_token
    try:
        proc = subprocess.run(
            ["gh", "auth", "token"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        raise RuntimeError("Missing GITHUB_TOKEN and `gh auth token` failed.") from exc
    token = proc.stdout.strip()
    if not token:
        raise RuntimeError("Resolved GitHub token is empty.")
    return token


def _graphql_post(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "User-Agent": "danyshs-profile-updater",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"GraphQL HTTP {exc.code}: {detail}") from exc
    body = json.loads(raw)
    if body.get("errors"):
        raise RuntimeError(f"GraphQL error: {body['errors']}")
    data = body.get("data")
    if not isinstance(data, dict):
        raise TypeError("GraphQL response missing data object.")
    return data


def _paginate(
    query: str, login: str, connection_key: str, token: str
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    cursor: str | None = None
    for _ in range(MAX_PAGES):
        data = _graphql_post(query, {"login": login, "cursor": cursor}, token)
        user = data.get("user")
        if not isinstance(user, dict):
            raise TypeError(f"User {login!r} not found in GraphQL response.")
        conn = user.get(connection_key)
        if not isinstance(conn, dict):
            raise TypeError(f"Connection {connection_key!r} missing.")
        nodes = conn.get("nodes") or []
        for node in nodes:
            if isinstance(node, dict):
                items.append(node)
        page_info = conn.get("pageInfo") or {}
        if not page_info.get("hasNextPage"):
            return items
        next_cursor = page_info.get("endCursor")
        if not isinstance(next_cursor, str) or not next_cursor:
            return items
        cursor = next_cursor
    raise RuntimeError(
        f"Pagination exceeded MAX_PAGES={MAX_PAGES} for {connection_key}."
    )


def fetch_oss_data(
    login: str, token: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    prs = _paginate(PRS_QUERY, login, "pullRequests", token)
    issues = _paginate(ISSUES_QUERY, login, "issues", token)
    return prs, issues


def fetch_user_id(login: str, token: str) -> str:
    data = _graphql_post(USER_ID_QUERY, {"login": login}, token)
    user = data.get("user")
    if not isinstance(user, dict) or not user.get("id"):
        raise TypeError(f"User id for {login!r} missing from GraphQL response.")
    return str(user["id"])


def fetch_default_branch_commits(
    repos: list[str], user_id: str, token: str
) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for repo_name in sorted(set(repos))[:MAX_CHERRY_PICK_REPOS]:
        if "/" not in repo_name:
            out[repo_name] = []
            continue
        owner, name = repo_name.split("/", 1)
        data = _graphql_post(
            REPO_HISTORY_QUERY, {"owner": owner, "name": name, "uid": user_id}, token
        )
        repo = data.get("repository")
        if not isinstance(repo, dict):
            out[repo_name] = []
            continue
        branch_ref = repo.get("defaultBranchRef") or {}
        target = branch_ref.get("target") or {}
        history = target.get("history") or {}
        nodes = history.get("nodes") or []
        out[repo_name] = [n for n in nodes if isinstance(n, dict)]
    return out


def _norm_headline(text: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip().lower()
    return re.sub(r"\s+\(#\d+\)$", "", clean)


def _pr_commit_nodes(pr: dict[str, Any]) -> list[dict[str, str]]:
    nodes = (pr.get("commits") or {}).get("nodes") or []
    out: list[dict[str, str]] = []
    for node in nodes:
        if not isinstance(node, dict):
            continue
        commit = node.get("commit")
        if not isinstance(commit, dict):
            continue
        out.append(
            {
                "oid": str(commit.get("oid") or ""),
                "headline": str(commit.get("messageHeadline") or ""),
                "authoredDate": str(commit.get("authoredDate") or ""),
            }
        )
    return out


def _is_declined_candidate(pr: dict[str, Any], login_lower: str) -> bool:
    closed_by = _last_closed_by(pr)
    closed_by_other = closed_by is not None and closed_by.lower() != login_lower
    return closed_by_other or _has_human_engagement(pr, login_lower)


def _find_cherry_pick_match(
    pr: dict[str, Any],
    repo_name: str,
    created_dt: datetime,
    repo_commits: dict[str, list[dict[str, Any]]],
    merged_oids: set[str],
    merged_headlines: set[str],
    merged_authored_dates: set[str],
    claimed_oids: set[str],
) -> dict[str, str] | None:
    commits = repo_commits.get(repo_name) or []
    if not commits:
        return None
    pr_commits = _pr_commit_nodes(pr)
    candidate_headlines = {
        _norm_headline(c["headline"]) for c in pr_commits if c["headline"]
    }
    candidate_authored_dates = {
        c["authoredDate"] for c in pr_commits if c["authoredDate"]
    }
    title = str(pr.get("title") or "").strip()
    if title:
        candidate_headlines.add(_norm_headline(title))
    if not candidate_headlines and not candidate_authored_dates:
        return None
    earliest = created_dt - timedelta(days=1)
    for commit in commits:
        oid = str(commit.get("oid") or "")
        headline = _norm_headline(str(commit.get("messageHeadline") or ""))
        authored_date = str(commit.get("authoredDate") or "")
        if not oid:
            continue
        if oid in merged_oids or oid in claimed_oids:
            continue
        if headline and headline in merged_headlines:
            continue
        if authored_date and authored_date in merged_authored_dates:
            continue
        committed_date = str(commit.get("committedDate") or "")
        if not committed_date or _parse_iso(committed_date) < earliest:
            continue
        date_match = bool(authored_date and authored_date in candidate_authored_dates)
        headline_match = bool(headline and headline in candidate_headlines)
        if date_match or headline_match:
            return {
                "oid": oid,
                "abbreviatedOid": str(commit.get("abbreviatedOid") or oid[:7]),
                "committedDate": committed_date,
                "url": str(commit.get("url") or ""),
            }
    return None


def _parse_iso(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _is_public_external(repo: dict[str, Any], login_lower: str) -> bool:
    if repo.get("isPrivate"):
        return False
    owner = (repo.get("owner") or {}).get("login", "")
    return bool(owner) and owner.lower() != login_lower


def _has_human_engagement(pr: dict[str, Any], login_lower: str) -> bool:
    for conn_key in ("comments", "reviews"):
        nodes = (pr.get(conn_key) or {}).get("nodes") or []
        for node in nodes:
            if not isinstance(node, dict):
                continue
            author = node.get("author")
            if not isinstance(author, dict):
                continue
            author_login = str(author.get("login") or "").lower()
            typename = str(author.get("__typename") or "")
            if not author_login or author_login == login_lower:
                continue
            if typename == "Bot" or author_login in KNOWN_BOT_LOGINS:
                continue
            if author_login.endswith("[bot]"):
                continue
            return True
    return False


def _last_closed_by(pr: dict[str, Any]) -> str | None:
    nodes = (pr.get("timelineItems") or {}).get("nodes") or []
    for node in reversed(nodes):
        if not isinstance(node, dict):
            continue
        actor = node.get("actor")
        if isinstance(actor, dict) and actor.get("login"):
            return str(actor["login"])
    return None


def _short_ref(repo: str, number: int, max_len: int = SHORT_REF_MAX_LEN) -> str:
    short_repo = repo.split("/", 1)[1] if "/" in repo else repo
    full = f"{short_repo}#{number}"
    if len(full) <= max_len:
        return full
    suffix = f"#{number}"
    keep = max(4, max_len - len(suffix) - 3)
    return f"{short_repo[:keep]}...{suffix}"


def _format_median_merge(merge_hours: list[float]) -> str:
    if not merge_hours:
        return "none"
    median_h = float(statistics.median(merge_hours))
    if median_h < 24.0:
        return f"{median_h:.1f}h"
    return f"{median_h / 24.0:.1f}d"


def classify_oss(
    raw_prs: list[dict[str, Any]],
    raw_issues: list[dict[str, Any]],
    login: str,
    repo_commits: dict[str, list[dict[str, Any]]] | None = None,
) -> ClassifiedOss:
    login_lower = login.lower()
    commits_map = repo_commits or {}
    merged: list[PrRecord] = []
    open_prs: list[PrRecord] = []
    declined: list[PrRecord] = []
    drops: list[dict[str, Any]] = []
    merge_hours_list: list[float] = []
    merged_oids_by_repo: dict[str, set[str]] = defaultdict(set)
    merged_headlines_by_repo: dict[str, set[str]] = defaultdict(set)
    merged_authored_dates_by_repo: dict[str, set[str]] = defaultdict(set)
    claimed_oids_by_repo: dict[str, set[str]] = defaultdict(set)
    closed_candidates: list[
        tuple[dict[str, Any], str, int, str, str, str, datetime]
    ] = []

    for pr in raw_prs:
        repo = pr.get("repository") or {}
        if not _is_public_external(repo, login_lower):
            continue
        repo_name = str(repo["nameWithOwner"])
        number = int(pr["number"])
        title = str(pr.get("title") or "").strip()
        url = str(pr.get("url") or "")
        state = str(pr.get("state") or "")
        created_at = str(pr.get("createdAt") or "")
        if repo_name.lower() in EXEMPT_REPOS:
            closed_at = str(pr.get("closedAt") or pr.get("mergedAt") or "")
            drops.append(
                {
                    "repo": repo_name,
                    "number": number,
                    "url": url,
                    "title": title,
                    "state": state,
                    "created_at": created_at,
                    "closed_at": closed_at,
                    "closed_by": _last_closed_by(pr) or "",
                    "reason": "exempt_co_owned_repo",
                }
            )
            continue
        created_dt = _parse_iso(created_at)

        if state == "MERGED":
            merged_at = str(pr.get("mergedAt") or "")
            hours = (_parse_iso(merged_at) - created_dt).total_seconds() / 3600.0
            hours = max(0.0, hours)
            merge_hours_list.append(hours)
            for c in _pr_commit_nodes(pr):
                if c["oid"]:
                    merged_oids_by_repo[repo_name].add(c["oid"])
                if c["headline"]:
                    merged_headlines_by_repo[repo_name].add(
                        _norm_headline(c["headline"])
                    )
                if c["authoredDate"]:
                    merged_authored_dates_by_repo[repo_name].add(c["authoredDate"])
            if title:
                merged_headlines_by_repo[repo_name].add(_norm_headline(title))
            merged.append(
                PrRecord(
                    repo=repo_name,
                    number=number,
                    title=title,
                    url=url,
                    state=state,
                    created_at=created_at,
                    merged_at=merged_at,
                    merge_hours=hours,
                )
            )
        elif state == "OPEN":
            open_prs.append(
                PrRecord(
                    repo=repo_name,
                    number=number,
                    title=title,
                    url=url,
                    state=state,
                    created_at=created_at,
                    is_draft=bool(pr.get("isDraft")),
                )
            )
        elif state == "CLOSED":
            closed_candidates.append(
                (pr, repo_name, number, title, url, created_at, created_dt)
            )

    for (
        pr,
        repo_name,
        number,
        title,
        url,
        created_at,
        created_dt,
    ) in closed_candidates:
        closed_at = str(pr.get("closedAt") or "")
        closed_by = _last_closed_by(pr)
        if _is_declined_candidate(pr, login_lower):
            match = _find_cherry_pick_match(
                pr,
                repo_name,
                created_dt,
                commits_map,
                merged_oids_by_repo[repo_name],
                merged_headlines_by_repo[repo_name],
                merged_authored_dates_by_repo[repo_name],
                claimed_oids_by_repo[repo_name],
            )
            if match is not None:
                claimed_oids_by_repo[repo_name].add(match["oid"])
                landed_at = match["committedDate"]
                hours = (_parse_iso(landed_at) - created_dt).total_seconds() / 3600.0
                hours = max(0.0, hours)
                merge_hours_list.append(hours)
                merged.append(
                    PrRecord(
                        repo=repo_name,
                        number=number,
                        title=title,
                        url=url,
                        state="MERGED",
                        created_at=created_at,
                        merged_at=landed_at,
                        merge_hours=hours,
                        cherry_picked_sha=match["abbreviatedOid"],
                        cherry_picked_url=match["url"],
                    )
                )
            else:
                declined.append(
                    PrRecord(
                        repo=repo_name,
                        number=number,
                        title=title,
                        url=url,
                        state="CLOSED",
                        created_at=created_at,
                        closed_at=closed_at,
                        closed_by=closed_by,
                    )
                )
        else:
            drops.append(
                {
                    "repo": repo_name,
                    "number": number,
                    "url": url,
                    "title": title,
                    "created_at": created_at,
                    "closed_at": closed_at,
                    "closed_by": closed_by or login,
                    "reason": "pre_review_self_close",
                }
            )

    issues: list[IssueRecord] = []
    for issue in raw_issues:
        repo = issue.get("repository") or {}
        if not _is_public_external(repo, login_lower):
            continue
        if str(repo["nameWithOwner"]).lower() in EXEMPT_REPOS:
            continue
        issues.append(
            IssueRecord(
                repo=str(repo["nameWithOwner"]),
                number=int(issue["number"]),
                title=str(issue.get("title") or "").strip(),
                url=str(issue.get("url") or ""),
                state=str(issue.get("state") or ""),
                created_at=str(issue.get("createdAt") or ""),
                closed_at=str(issue["closedAt"]) if issue.get("closedAt") else None,
            )
        )

    merged.sort(key=lambda p: (p.merged_at or "", p.repo, p.number), reverse=True)
    open_prs.sort(key=lambda p: (p.created_at, p.repo, p.number), reverse=True)
    declined.sort(key=lambda p: (p.closed_at or "", p.repo, p.number), reverse=True)
    drops.sort(
        key=lambda d: (str(d.get("closed_at") or ""), str(d["repo"]), int(d["number"])),
        reverse=True,
    )
    issues.sort(key=lambda i: (i.created_at, i.repo, i.number), reverse=True)

    total_prs = len(merged) + len(open_prs) + len(declined)
    repos_merged = {p.repo for p in merged}
    repos_open = {p.repo for p in open_prs}
    repos_total = repos_merged | repos_open | {p.repo for p in declined}

    oldest = min(open_prs, key=lambda p: (p.created_at, p.repo, p.number), default=None)
    latest_declined = declined[0] if declined else None

    activity_dates: list[str] = []
    for pr in merged + open_prs + declined:
        for ts in (pr.merged_at, pr.closed_at, pr.created_at):
            if ts:
                activity_dates.append(ts[:10])
    for drop in drops:
        for key in ("closed_at", "created_at"):
            val = str(drop.get(key) or "")
            if val:
                activity_dates.append(val[:10])
    for issue in issues:
        for ts in (issue.closed_at, issue.created_at):
            if ts:
                activity_dates.append(ts[:10])
    latest_activity_date = max(activity_dates) if activity_dates else "none"

    summary = OssSummary(
        merged_count=len(merged),
        open_count=len(open_prs),
        declined_count=len(declined),
        dropped_count=len(drops),
        total_prs=total_prs,
        external_repos_total=len(repos_total),
        external_repos_merged=len(repos_merged),
        open_repos_count=len(repos_open),
        median_merge_label=_format_median_merge(merge_hours_list),
        oldest_open_date=oldest.created_at[:10] if oldest else "none",
        oldest_open_ref=(
            _short_ref(oldest.repo, oldest.number, OLDEST_REF_MAX_LEN)
            if oldest
            else "none"
        ),
        latest_declined_ref=(
            _short_ref(latest_declined.repo, latest_declined.number)
            if latest_declined
            else "none"
        ),
        latest_activity_date=latest_activity_date,
        issues_total=len(issues),
        issues_open=sum(1 for i in issues if i.state == "OPEN"),
        cherry_picked_count=sum(1 for p in merged if p.cherry_picked_sha is not None),
    )
    return ClassifiedOss(
        merged=merged,
        open_prs=open_prs,
        declined=declined,
        drops=drops,
        issues=issues,
        summary=summary,
    )


def _segment_widths(counts: list[int], total_px: int, min_px: int) -> list[int]:
    total = sum(counts)
    if total <= 0:
        return [0 for _ in counts]
    widths = [round(total_px * c / total) for c in counts]
    for i, c in enumerate(counts):
        if c > 0 and widths[i] < min_px:
            widths[i] = min_px
    diff = sum(widths) - total_px
    if diff != 0:
        largest = max(range(len(counts)), key=lambda i: widths[i])
        widths[largest] = max(0, widths[largest] - diff)
    return widths


def render_svg(summary: OssSummary, theme: str) -> str:
    if theme not in THEMES:
        raise ValueError(f"Unknown theme: {theme!r}")
    c = THEMES[theme]
    seg_counts = [summary.merged_count, summary.open_count, summary.declined_count]
    seg_colors = [c["green"], c["amber"], c["red"]]
    seg_widths = _segment_widths(seg_counts, BAR_WIDTH_PX, BAR_MIN_SEG_PX)

    bar_rects: list[str] = []
    cur_x = 24
    for w, color in zip(seg_widths, seg_colors):
        if w <= 0:
            continue
        bar_rects.append(
            f'<rect x="{cur_x}" y="68" width="{w}" height="10" fill="{color}"/>'
        )
        cur_x += w
    bars_xml = "\n    ".join(bar_rects)

    oldest_val = (
        f"{summary.oldest_open_date} ({summary.oldest_open_ref})"
        if summary.open_count > 0
        else "none"
    )
    if summary.declined_count == 1:
        declined_val = f"1 ({summary.latest_declined_ref})"
    else:
        declined_val = str(summary.declined_count)

    has_cp = summary.cherry_picked_count > 0
    landed_noun = "landed" if has_cp else "merged"
    pr_noun = "PR" if summary.total_prs == 1 else "PRs"
    repo_noun = "repo" if summary.external_repos_total == 1 else "repos"
    bar_caption = (
        f"{summary.total_prs} upstream {pr_noun} across "
        f"{summary.external_repos_total} {repo_noun}"
    )

    left_rows = [
        (
            "Landed / opened PRs",
            f"{summary.merged_count} / {summary.total_prs}",
        ),
        (
            "External repos",
            f"{summary.external_repos_total} touched ({summary.external_repos_merged} {landed_noun})",
        ),
        (
            f"Median time to {'land' if has_cp else 'merge'}",
            summary.median_merge_label,
        ),
    ]
    right_rows = [
        ("Oldest open PR", oldest_val),
        ("Closed by maintainer", declined_val),
        (
            "External issues filed",
            f"{summary.issues_total} ({summary.issues_open} open)",
        ),
    ]

    sans = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    mono = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

    rows_xml_parts: list[str] = []
    for y, (label, value) in zip((136, 160, 184), left_rows):
        rows_xml_parts.append(
            f'<text x="24" y="{y}" font-family="{sans}" font-size="13" fill="{c["muted"]}">{xml_escape(label)}</text>'
        )
        rows_xml_parts.append(
            f'<text x="396" y="{y}" text-anchor="end" font-family="{mono}" font-size="13" font-weight="600" fill="{c["text"]}">{xml_escape(value)}</text>'
        )
    for y, (label, value) in zip((136, 160, 184), right_rows):
        rows_xml_parts.append(
            f'<text x="444" y="{y}" font-family="{sans}" font-size="13" fill="{c["muted"]}">{xml_escape(label)}</text>'
        )
        rows_xml_parts.append(
            f'<text x="816" y="{y}" text-anchor="end" font-family="{mono}" font-size="13" font-weight="600" fill="{c["text"]}">{xml_escape(value)}</text>'
        )
    rows_xml = "\n  ".join(rows_xml_parts)

    footer_parts = ["Source: GitHub GraphQL (public)"]
    if has_cp:
        footer_parts.append(f"{summary.cherry_picked_count} cherry-picked on main")
    footer = " · ".join(footer_parts)

    header_right = (
        f"last activity {summary.latest_activity_date}"
        if summary.latest_activity_date != "none"
        else "no public activity"
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="228" viewBox="0 0 840 228" role="img" aria-label="Upstream PR summary for {xml_escape(LOGIN)}">
  <defs>
    <clipPath id="card-clip">
      <rect x="0.5" y="0.5" width="839" height="227" rx="8"/>
    </clipPath>
    <clipPath id="bar-clip">
      <rect x="24" y="68" width="{BAR_WIDTH_PX}" height="10" rx="5"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="839" height="227" rx="8" fill="{c["bg"]}"/>
  <g clip-path="url(#card-clip)">
    <rect x="0" y="0" width="840" height="40" fill="{c["header_bg"]}"/>
    <line x1="0" y1="40" x2="840" y2="40" stroke="{c["border"]}" stroke-width="1"/>
  </g>
  <rect x="0.5" y="0.5" width="839" height="227" rx="8" fill="none" stroke="{c["border"]}" stroke-width="1"/>
  <text x="24" y="25" font-family="{mono}" font-size="13" font-weight="600" fill="{c["text"]}">{xml_escape(LOGIN)} / upstream prs</text>
  <text x="816" y="25" text-anchor="end" font-family="{mono}" font-size="12" fill="{c["muted"]}">{xml_escape(header_right)}</text>
  <text x="24" y="58" font-family="{sans}" font-size="12" font-weight="600" fill="{c["text"]}">{xml_escape(bar_caption)}</text>
  <rect x="24" y="68" width="{BAR_WIDTH_PX}" height="10" rx="5" fill="{c["track"]}"/>
  <g clip-path="url(#bar-clip)">
    {bars_xml}
  </g>
  <circle cx="28" cy="92" r="4" fill="{c["green"]}"/>
  <text x="38" y="96" font-family="{sans}" font-size="12" fill="{c["text"]}">{xml_escape(f"{summary.merged_count} {landed_noun}")}</text>
  <circle cx="154" cy="92" r="4" fill="{c["amber"]}"/>
  <text x="164" y="96" font-family="{sans}" font-size="12" fill="{c["text"]}">{xml_escape(f"{summary.open_count} open")}</text>
  <circle cx="260" cy="92" r="4" fill="{c["red"]}"/>
  <text x="270" y="96" font-family="{sans}" font-size="12" fill="{c["text"]}">{xml_escape(f"{summary.declined_count} closed by maintainer")}</text>
  <line x1="24" y1="110" x2="816" y2="110" stroke="{c["divider"]}" stroke-width="1"/>
  <line x1="420" y1="122" x2="420" y2="190" stroke="{c["divider"]}" stroke-width="1"/>
  {rows_xml}
  <text x="24" y="213" font-family="{sans}" font-size="11" fill="{c["muted"]}">{xml_escape(footer)}</text>
</svg>
"""
    ET.fromstring(svg)
    return svg


def _escape_md_title(title: str, max_len: int | None = None) -> str:
    clean = re.sub(r"\s+", " ", title).strip()
    if max_len is not None and len(clean) > max_len:
        clean = clean[: max_len - 3].rstrip() + "..."
    # Escape characters that break Markdown bullets, tables, or inline HTML.
    clean = clean.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    clean = clean.replace("|", "\\|")
    return clean


def _select_diverse_recent(
    prs: list[PrRecord], limit: int = HERO_LIMIT
) -> list[PrRecord]:
    """Pick the newest PR per distinct repo first, then backfill by recency."""
    picked: list[PrRecord] = []
    seen_repos: set[str] = set()
    seen_keys: set[tuple[str, int]] = set()
    for pr in prs:
        if len(picked) >= limit:
            return picked
        if pr.repo in seen_repos:
            continue
        seen_repos.add(pr.repo)
        seen_keys.add((pr.repo, pr.number))
        picked.append(pr)
    for pr in prs:
        if len(picked) >= limit:
            break
        key = (pr.repo, pr.number)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        picked.append(pr)
    return picked


def _select_landed_preview(
    merged: list[PrRecord],
    pinned_refs: tuple[str, ...] = PINNED_WINS,
    limit: int = HERO_LIMIT,
) -> list[PrRecord]:
    """Pin matching landed PRs first in order, then fill with diverse recent PRs."""
    by_ref = {f"{pr.repo.lower()}#{pr.number}": pr for pr in merged}
    picked: list[PrRecord] = []
    seen_repos: set[str] = set()
    seen_keys: set[tuple[str, int]] = set()
    for ref in pinned_refs:
        if len(picked) >= limit:
            return picked
        pr = by_ref.get(ref.strip().lower())
        if pr is None:
            continue
        key = (pr.repo, pr.number)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        seen_repos.add(pr.repo)
        picked.append(pr)
    for pr in merged:
        if len(picked) >= limit:
            return picked
        if pr.repo in seen_repos:
            continue
        key = (pr.repo, pr.number)
        if key in seen_keys:
            continue
        seen_repos.add(pr.repo)
        seen_keys.add(key)
        picked.append(pr)
    for pr in merged:
        if len(picked) >= limit:
            break
        key = (pr.repo, pr.number)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        picked.append(pr)
    return picked


def _format_landed_tail(pr: PrRecord) -> str:
    date = (pr.merged_at or "")[:10]
    if pr.cherry_picked_sha and pr.cherry_picked_url:
        return f"([cherry-picked `{pr.cherry_picked_sha}`]({pr.cherry_picked_url}), {date})"
    return f"({date})"


def render_markdown(
    data: ClassifiedOss, pinned_refs: tuple[str, ...] = PINNED_WINS
) -> str:
    s = data.summary
    has_cp = s.cherry_picked_count > 0
    landed_word = "landed" if has_cp else "merged"
    landed_title = "Landed" if has_cp else "Merged"
    latest_merged = _select_landed_preview(data.merged, pinned_refs, HERO_LIMIT)
    open_preview = _select_diverse_recent(data.open_prs, HERO_LIMIT)

    merged_lines = (
        [
            f"- [**{pr.repo}#{pr.number}**]({pr.url}): "
            f"{_escape_md_title(pr.title, TITLE_MAX_LEN)} {_format_landed_tail(pr)}"
            for pr in latest_merged
        ]
        if latest_merged
        else ["- None yet."]
    )
    open_lines = (
        [
            f"- [**{pr.repo}#{pr.number}**]({pr.url}): "
            f"{_escape_md_title(pr.title, TITLE_MAX_LEN)} ({pr.created_at[:10]})"
            for pr in open_preview
        ]
        if open_preview
        else ["- None currently open."]
    )

    lines: list[str] = [
        "<picture>",
        '  <source media="(prefers-color-scheme: dark)" srcset="./assets/oss-dark.svg">',
        '  <source media="(prefers-color-scheme: light)" srcset="./assets/oss-light.svg">',
        f'  <img alt="Upstream OSS summary for {LOGIN}" src="./assets/oss-light.svg" width="840">',
        "</picture>",
        "",
        '<table width="100%">',
        "<tr>",
        '<td valign="top" width="50%">',
        "",
        f"#### Latest {landed_word} ({s.merged_count} across {s.external_repos_merged} repos)",
        "",
        *merged_lines,
        "",
        "</td>",
        '<td valign="top" width="50%">',
        "",
        f"#### Open / waiting ({s.open_count} across {s.open_repos_count} repos)",
        "",
        *open_lines,
        "",
        "</td>",
        "</tr>",
        "</table>",
    ]

    if data.declined:
        declined_items = [
            f"[{pr.repo}#{pr.number}]({pr.url}): {_escape_md_title(pr.title)} "
            f"(closed by @{pr.closed_by or 'maintainer'}, {(pr.closed_at or '')[:10]})"
            for pr in data.declined
        ]
        lines.extend(
            [
                "",
                f"**Closed by maintainer ({s.declined_count}):** "
                + ", ".join(declined_items),
            ]
        )

    cp_note = f" ({s.cherry_picked_count} cherry-picked)" if has_cp else ""
    lines.extend(
        [
            "",
            "<details>",
            (
                f"<summary>Full upstream ledger: {s.merged_count} {landed_word}{cp_note}, "
                f"{s.open_count} open, {s.declined_count} closed by maintainer, "
                f"{s.issues_total} external issues</summary>"
            ),
            "",
            f"#### {landed_title} PRs by repo ({s.merged_count})",
            "",
        ]
    )

    by_repo: dict[str, list[PrRecord]] = defaultdict(list)
    for pr in data.merged:
        by_repo[pr.repo].append(pr)
    repo_order = sorted(
        by_repo.items(),
        key=lambda kv: (len(kv[1]), kv[1][0].merged_at or ""),
        reverse=True,
    )
    if repo_order:
        for repo_name, repo_prs in repo_order:
            lines.append(
                f"- **[{repo_name}](https://github.com/{repo_name})** ({len(repo_prs)})"
            )
            for pr in repo_prs:
                lines.append(
                    f"  - [#{pr.number}]({pr.url}): {_escape_md_title(pr.title)} "
                    f"{_format_landed_tail(pr)}"
                )
    else:
        lines.append("- None yet.")

    lines.extend(["", f"#### All open PRs ({s.open_count})", ""])
    open_oldest_first = sorted(
        data.open_prs, key=lambda p: (p.created_at, p.repo, p.number)
    )
    if open_oldest_first:
        for pr in open_oldest_first:
            draft_tag = " [draft]" if pr.is_draft else ""
            lines.append(
                f"- [{pr.repo}#{pr.number}]({pr.url}){draft_tag}: "
                f"{_escape_md_title(pr.title)} (opened {pr.created_at[:10]})"
            )
    else:
        lines.append("- None currently open.")

    lines.extend(["", f"#### External issues filed ({s.issues_total})", ""])
    if data.issues:
        for issue in data.issues:
            lines.append(
                f"- [{issue.state}] [{issue.repo}#{issue.number}]({issue.url}): "
                f"{_escape_md_title(issue.title)} ({issue.created_at[:10]})"
            )
    else:
        lines.append("- None yet.")

    lines.extend(["", "</details>"])
    return "\n".join(lines)


def build_drops_payload(drops: list[dict[str, Any]]) -> str:
    reason_counts = Counter(str(item["reason"]) for item in drops)
    payload = {
        "summary_by_reason": dict(sorted(reason_counts.items())),
        "items": drops,
    }
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def replace_marked_section(content: str, replacement: str) -> str:
    start_idx = content.find(MARKER_START)
    end_idx = content.find(MARKER_END)
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        raise ValueError(
            f"Missing or misordered markers ({MARKER_START} / {MARKER_END})."
        )
    before = content[: start_idx + len(MARKER_START)]
    after = content[end_idx:]
    return f"{before}\n{replacement}\n{after}"


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    readme_path = repo_root / "README.md"
    assets_dir = repo_root / "assets"
    drops_path = repo_root / "drops.json"

    token = resolve_token()

    raw_prs, raw_issues = fetch_oss_data(LOGIN, token)
    login_lower = LOGIN.lower()
    closed_repos = [
        str((pr.get("repository") or {})["nameWithOwner"])
        for pr in raw_prs
        if pr.get("state") == "CLOSED"
        and _is_public_external(pr.get("repository") or {}, login_lower)
        and str((pr.get("repository") or {})["nameWithOwner"]).lower()
        not in EXEMPT_REPOS
        and _is_declined_candidate(pr, login_lower)
    ]
    repo_commits: dict[str, list[dict[str, Any]]] = {}
    if closed_repos:
        user_id = fetch_user_id(LOGIN, token)
        repo_commits = fetch_default_branch_commits(closed_repos, user_id, token)

    classified = classify_oss(raw_prs, raw_issues, LOGIN, repo_commits)

    assets_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        svg = render_svg(classified.summary, theme)
        (assets_dir / f"oss-{theme}.svg").write_text(svg, encoding="utf-8")

    drops_path.write_text(
        build_drops_payload(classified.drops),
        encoding="utf-8",
    )

    readme_text = readme_path.read_text(encoding="utf-8")
    updated_readme = replace_marked_section(readme_text, render_markdown(classified))
    readme_path.write_text(updated_readme, encoding="utf-8")

    s = classified.summary
    print(
        f"last_activity={s.latest_activity_date}: merged={s.merged_count} "
        f"(cherry_picked={s.cherry_picked_count}) open={s.open_count} "
        f"declined={s.declined_count} dropped={s.dropped_count} "
        f"issues={s.issues_total} repos={s.external_repos_total}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
