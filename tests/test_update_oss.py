"""Unit tests for scripts/update_oss.py."""

from __future__ import annotations

import json
import sys
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import update_oss  # pyright: ignore[reportMissingImports]


def _make_pr(
    owner: str,
    name: str,
    number: int,
    state: str,
    created_at: str,
    *,
    title: str = "Fix bug",
    is_private: bool = False,
    merged_at: str | None = None,
    closed_at: str | None = None,
    closed_by: str | None = None,
    comments: list[tuple[str, str]] | None = None,
    reviews: list[tuple[str, str]] | None = None,
    is_draft: bool = False,
    commits: list[tuple[str, str]] | None = None,
) -> dict[str, object]:
    timeline = (
        [{"actor": {"login": closed_by}, "createdAt": closed_at or created_at}]
        if closed_by is not None
        else []
    )
    return {
        "number": number,
        "title": title,
        "url": f"https://github.com/{owner}/{name}/pull/{number}",
        "state": state,
        "isDraft": is_draft,
        "createdAt": created_at,
        "mergedAt": merged_at,
        "closedAt": closed_at,
        "author": {"login": "danyshs"},
        "repository": {
            "nameWithOwner": f"{owner}/{name}",
            "isPrivate": is_private,
            "owner": {"login": owner},
        },
        "timelineItems": {"nodes": timeline},
        "comments": {
            "nodes": [
                {"author": {"login": u, "__typename": t}} for u, t in (comments or [])
            ]
        },
        "reviews": {
            "nodes": [
                {"author": {"login": u, "__typename": t}} for u, t in (reviews or [])
            ]
        },
        "commits": {
            "nodes": [
                {"commit": {"oid": oid, "messageHeadline": msg}}
                for oid, msg in (commits or [])
            ]
        },
    }


def _make_issue(
    owner: str,
    name: str,
    number: int,
    state: str,
    created_at: str,
    *,
    title: str = "Issue title",
    is_private: bool = False,
) -> dict[str, object]:
    return {
        "number": number,
        "title": title,
        "url": f"https://github.com/{owner}/{name}/issues/{number}",
        "state": state,
        "createdAt": created_at,
        "closedAt": None,
        "repository": {
            "nameWithOwner": f"{owner}/{name}",
            "isPrivate": is_private,
            "owner": {"login": owner},
        },
    }


class UpdateOssTests(unittest.TestCase):
    def test_classify_splits_closed_and_filters_private_and_own(self) -> None:
        now = datetime(2026, 12, 29, 2, 0, tzinfo=timezone.utc)
        raw_prs = [
            _make_pr(
                "acme",
                "lib",
                1,
                "MERGED",
                "2026-12-01T00:00:00Z",
                merged_at="2026-12-03T12:00:00Z",
                title="Merged A & B <T>",
            ),
            _make_pr(
                "acme",
                "lib",
                2,
                "OPEN",
                "2026-11-29T00:00:00Z",
                title="Old open PR",
                is_draft=True,
            ),
            _make_pr(
                "corp",
                "app",
                3,
                "CLOSED",
                "2026-12-10T00:00:00Z",
                closed_at="2026-12-11T00:00:00Z",
                closed_by="maintainer",
                title="Declined by maintainer",
            ),
            _make_pr(
                "corp",
                "tool",
                4,
                "CLOSED",
                "2026-12-12T00:00:00Z",
                closed_at="2026-12-13T00:00:00Z",
                closed_by="danyshs",
                comments=[("reviewer", "User")],
                title="Self-closed after human comment",
            ),
            _make_pr(
                "school",
                "first-pr",
                5,
                "CLOSED",
                "2026-12-01T00:00:00Z",
                closed_at="2026-12-02T00:00:00Z",
                closed_by="danyshs",
                comments=[("vercel", "Bot")],
                title="Self-closed bot only",
            ),
            _make_pr(
                "other",
                "repo",
                6,
                "CLOSED",
                "2026-12-01T00:00:00Z",
                closed_at="2026-12-01T01:00:00Z",
                closed_by="danyshs",
                title="Self-closed pre-review",
            ),
            _make_pr(
                "danyshs",
                "own",
                7,
                "MERGED",
                "2026-12-01T00:00:00Z",
                merged_at="2026-12-01T02:00:00Z",
            ),
            _make_pr(
                "secret",
                "priv",
                8,
                "OPEN",
                "2026-12-01T00:00:00Z",
                is_private=True,
            ),
        ]
        raw_issues = [
            _make_issue("acme", "lib", 10, "OPEN", "2026-12-20T00:00:00Z"),
            _make_issue("acme", "lib", 11, "CLOSED", "2026-12-10T00:00:00Z"),
            _make_issue("danyshs", "own", 12, "OPEN", "2026-12-20T00:00:00Z"),
            _make_issue(
                "secret", "priv", 13, "OPEN", "2026-12-20T00:00:00Z", is_private=True
            ),
        ]

        res = update_oss.classify_oss(raw_prs, raw_issues, "danyshs", now)
        s = res.summary

        self.assertEqual(s.merged_count, 1)
        self.assertEqual(s.open_count, 1)
        self.assertEqual(s.declined_count, 2)
        self.assertEqual(s.dropped_count, 2)
        self.assertEqual(s.total_prs, 4)
        self.assertEqual(s.external_repos_total, 3)
        self.assertEqual(s.external_repos_merged, 1)
        self.assertEqual(s.open_repos_count, 1)
        self.assertEqual(s.median_merge_label, "2.5d")
        self.assertEqual(s.oldest_open_days, 30)
        self.assertEqual(s.oldest_open_ref, "lib#2")
        self.assertEqual(s.issues_total, 2)
        self.assertEqual(s.issues_open, 1)
        self.assertEqual([d["number"] for d in res.drops], [5, 6])
        self.assertTrue(all(d["reason"] == "pre_review_self_close" for d in res.drops))

        drops_obj = json.loads(update_oss.build_drops_payload(res.drops, "2026-12-29"))
        self.assertEqual(drops_obj["summary_by_reason"], {"pre_review_self_close": 2})

        md = update_oss.render_markdown(res)
        self.assertIn("Merged A &amp; B &lt;T&gt;", md)
        self.assertNotIn("\u2014", md)
        self.assertNotIn("LOC", md)

    def test_empty_state_and_svg_escaping(self) -> None:
        now = datetime(2026, 12, 29, 0, 0, tzinfo=timezone.utc)
        res = update_oss.classify_oss([], [], "danyshs", now)
        self.assertEqual(res.summary.total_prs, 0)
        self.assertEqual(res.summary.median_merge_label, "none")

        for theme in ("dark", "light"):
            svg = update_oss.render_svg(res.summary, theme, "2026-12-29")
            ET.fromstring(svg)
            self.assertNotIn("\u2014", svg)
            self.assertNotIn("LOC", svg)
            self.assertNotIn("%", svg)

        special = update_oss.OssSummary(
            merged_count=5,
            open_count=2,
            declined_count=1,
            dropped_count=1,
            total_prs=8,
            external_repos_total=4,
            external_repos_merged=3,
            open_repos_count=2,
            median_merge_label="12.5h",
            oldest_open_days=40,
            oldest_open_ref="a&b<c>#99",
            latest_declined_ref="x>y#1",
            issues_total=3,
            issues_open=1,
        )
        for theme in ("dark", "light"):
            svg = update_oss.render_svg(special, theme, "2026-12-29")
            ET.fromstring(svg)
            self.assertIn("a&amp;b&lt;c&gt;#99", svg)
            self.assertIn("1 (x&gt;y#1)", svg)
            self.assertIn("8 upstream PRs across 4 repos", svg)
            self.assertIn("Landed / opened PRs", svg)
            self.assertIn("5 / 8", svg)
            self.assertIn("1 excluded (drops.json)", svg)
            self.assertNotIn("%", svg)

    def test_segment_widths_keep_nonzero_visible_and_exact_sum(self) -> None:
        widths = update_oss._segment_widths([200, 10, 1], 792, 6)
        self.assertEqual(sum(widths), 792)
        self.assertGreaterEqual(widths[2], 6)

    def test_open_preview_deduplicates_newest_and_oldest(self) -> None:
        prs = [
            update_oss.PrRecord(
                repo="org/r",
                number=n,
                title=f"PR {n}",
                url=f"https://example.com/{n}",
                state="OPEN",
                created_at=f"2026-12-{20 - n:02d}T00:00:00Z",
                age_days=n,
            )
            for n in range(1, 9)
        ]
        preview = update_oss._select_open_preview(prs)
        self.assertEqual([p.number for p in preview], [1, 2, 3, 4, 8, 7])

    def test_replace_marked_section(self) -> None:
        src = "head\n<!-- oss-ledger:start -->\nold\n<!-- oss-ledger:end -->\ntail\n"
        out = update_oss.replace_marked_section(src, "new body")
        self.assertEqual(
            out,
            "head\n<!-- oss-ledger:start -->\nnew body\n<!-- oss-ledger:end -->\ntail\n",
        )
        with self.assertRaises(ValueError):
            update_oss.replace_marked_section("no markers here", "new")

    def test_cherry_pick_detection_and_merged_dedupe(self) -> None:
        now = datetime(2026, 12, 29, 3, 0, tzinfo=timezone.utc)
        raw_prs = [
            _make_pr(
                "ash",
                "phones",
                73,
                "CLOSED",
                "2026-12-28T21:34:39Z",
                closed_at="2026-12-29T02:55:40Z",
                closed_by="ash",
                title="gpu_image: release AHardwareBuffer ref",
                commits=[
                    (
                        "9b38ff0000000000000000000000000000000000",
                        "Release temporary AHardwareBuffer ref on createImageKHR success",
                    )
                ],
            ),
            _make_pr(
                "ash",
                "phones",
                70,
                "MERGED",
                "2026-12-20T00:00:00Z",
                merged_at="2026-12-21T00:00:00Z",
                title="Already merged fix",
                commits=[
                    (
                        "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                        "Already merged fix",
                    )
                ],
            ),
            _make_pr(
                "ash",
                "phones",
                71,
                "CLOSED",
                "2026-12-20T00:00:00Z",
                closed_at="2026-12-21T01:00:00Z",
                closed_by="ash",
                title="Already merged fix",
                commits=[
                    (
                        "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
                        "Already merged fix",
                    )
                ],
            ),
            _make_pr(
                "nik",
                "aero",
                2493,
                "CLOSED",
                "2026-12-24T00:00:00Z",
                closed_at="2026-12-24T14:00:00Z",
                closed_by="nik",
                title="Detect on-disk updates",
                commits=[
                    (
                        "cccccccccccccccccccccccccccccccccccccccc",
                        "Detect on-disk updates",
                    )
                ],
            ),
        ]
        repo_commits: dict[str, list[dict[str, object]]] = {
            "ash/phones": [
                {
                    "oid": "1e47fed746870071be399f62d7d200a63af22e59",
                    "abbreviatedOid": "1e47fed",
                    "messageHeadline": (
                        "Release temporary AHardwareBuffer ref on createImageKHR success"
                    ),
                    "committedDate": "2026-12-29T01:37:44Z",
                    "url": "https://github.com/ash/phones/commit/1e47fed",
                },
                {
                    "oid": "dddddddddddddddddddddddddddddddddddddddd",
                    "abbreviatedOid": "ddddddd",
                    "messageHeadline": "Already merged fix (#70)",
                    "committedDate": "2026-12-21T00:00:00Z",
                    "url": "https://github.com/ash/phones/commit/ddddddd",
                },
            ],
            "nik/aero": [],
        }

        res = update_oss.classify_oss(raw_prs, [], "danyshs", now, repo_commits)
        s = res.summary
        self.assertEqual(s.merged_count, 2)
        self.assertEqual(s.cherry_picked_count, 1)
        self.assertEqual(s.declined_count, 2)
        self.assertEqual(s.total_prs, 4)
        self.assertEqual(res.merged[0].number, 73)
        self.assertEqual(res.merged[0].cherry_picked_sha, "1e47fed")
        self.assertEqual([p.number for p in res.declined], [2493, 71])

        md = update_oss.render_markdown(res)
        self.assertIn(
            "[cherry-picked `1e47fed`](https://github.com/ash/phones/commit/1e47fed)",
            md,
        )
        self.assertIn("Latest landed", md)
        self.assertIn("1 cherry-picked", md)

        for theme in ("dark", "light"):
            svg = update_oss.render_svg(s, theme, "2026-12-29")
            ET.fromstring(svg)
            self.assertIn("1 cherry-picked on main", svg)
            self.assertIn("2 landed", svg)
            self.assertIn("4 upstream PRs across 2 repos", svg)
            self.assertNotIn("%", svg)

    def test_exempt_co_owned_repo_logged_in_drops(self) -> None:
        now = datetime(2026, 12, 29, 3, 0, tzinfo=timezone.utc)
        raw_prs = [
            _make_pr(
                "Golemh",
                "OpenManic",
                6,
                "MERGED",
                "2026-12-01T00:00:00Z",
                merged_at="2026-12-01T15:00:00Z",
                title="ci: fmt, clippy and tests",
            ),
            _make_pr(
                "Golemh",
                "OpenManic",
                7,
                "OPEN",
                "2026-12-15T00:00:00Z",
                title="fix: ask for consent",
            ),
            _make_pr(
                "other",
                "repo",
                9,
                "CLOSED",
                "2026-12-01T00:00:00Z",
                closed_at="2026-12-01T02:00:00Z",
                closed_by="danyshs",
                title="Self-closed pre-review",
            ),
            _make_pr(
                "acme",
                "lib",
                1,
                "MERGED",
                "2026-12-10T00:00:00Z",
                merged_at="2026-12-11T00:00:00Z",
                title="Real upstream fix",
            ),
        ]
        raw_issues = [
            _make_issue("Golemh", "OpenManic", 20, "OPEN", "2026-12-10T00:00:00Z"),
            _make_issue("acme", "lib", 21, "OPEN", "2026-12-11T00:00:00Z"),
        ]
        res = update_oss.classify_oss(raw_prs, raw_issues, "danyshs", now)
        s = res.summary
        self.assertEqual(s.merged_count, 1)
        self.assertEqual(s.open_count, 0)
        self.assertEqual(s.total_prs, 1)
        self.assertEqual(s.external_repos_total, 1)
        self.assertEqual(s.issues_total, 1)
        self.assertEqual(s.dropped_count, 3)

        drops_obj = json.loads(update_oss.build_drops_payload(res.drops, "2026-12-29"))
        self.assertEqual(
            drops_obj["summary_by_reason"],
            {"exempt_co_owned_repo": 2, "pre_review_self_close": 1},
        )
        self.assertNotIn("OpenManic", update_oss.render_markdown(res))


if __name__ == "__main__":
    unittest.main()
