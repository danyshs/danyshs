### Danysh S

Systems and AI engineer in Kitchener, ON. I work on local model inference, Android/C++ graphics and USB stacks, and coding-agent tooling.

---

## Projects

- **[Carty](https://github.com/danyshs/carty)** (`Dart, C++ FFI, LiteRT-LM`): Turns a phone walk-through video into an offline top-down D&D map. My first version asked an LLM to draw rooms directly and got 41 identical walls at ~50 s/frame, so I moved geometry to classical CV (`ARCore VIO` + occupancy fusion) and limited on-device Gemma 4 E2B (`~6 s` load, `~2.44 GiB` RAM) to proposing reviewable edits on low-confidence cells.
- **[Winlator PowerVR Case Study](https://github.com/danyshs/winlator-powervr-casestudy)** (`C, Mesa Zink, Vulkan`): Debugged *Mewgenics* and *Slay the Spire 2* on a Pixel 11 Pro XL (`Tensor G6`, PowerVR GPU) by isolating stacked black-screen failures one APK build at a time. I wrote 4 Mesa 22.2.5 patches and about 90 tests (77 of them just for the FPS counter), and *Mewgenics* now renders and plays on device.
- **[agent-kit](https://github.com/danyshs/agent-kit)** (`Python`): 14 Claude Code plugins (plus a 3-plugin `starter` bundle) split into deterministic pre-tool hooks (spend budgets, launch/turn caps, git push/fork guards), thin rules (`352` always-on words across 8 rules, CI-capped at `400`), and on-demand skills, backed by A/B steering evals on two models and zero-skip CI.
- **[DualSense-Probe-Android](https://github.com/danyshs/DualSense-Probe-Android)** (`Kotlin, Compose, USB HID`): A raw `joy.cpl` for PS5 controllers on Android, showing standard `InputService` events side-by-side with direct USB HID reports so you can see where Android drops mute, jack-detect, or touchpad input.
- **[Clean Haul](https://github.com/danyshs/clean-haul)** (`TypeScript, Cloudflare Workers, Postgres`): Two-party custody ledger for septic trucks in Tamarindo, Costa Rica (`K-Dub Hacks 2026`). Hauls settle from an append-only event log only after the treatment plant confirms received volume; drivers cannot certify their own drop-offs, and missing volumes stay `Unknown`.

---

## Upstream OSS

<!-- oss-ledger:start -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/oss-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/oss-light.svg">
  <img alt="Upstream OSS summary for danyshs" src="./assets/oss-light.svg" width="840">
</picture>

<table width="100%">
<tr>
<td valign="top" width="50%">

#### Latest landed (21 across 8 repos)

- [**StevenMXZ/Winlator-Ludashi#852**](https://github.com/StevenMXZ/Winlator-Ludashi/pull/852): Update .lnk Exec on shortcut rename and allow same-container... (2026-12-31)
- [**ashmerra/wehavephones#75**](https://github.com/ashmerra/wehavephones/pull/75): Add stick directional tolerance and floating stick area settings ([cherry-picked `c566a75`](https://github.com/ashmerra/wehavephones/commit/c566a75ec633f0abd8b0137082fc9861a25d7496), 2026-12-31)
- [**brunodev85/winlator-app#152**](https://github.com/brunodev85/winlator-app/pull/152): app: add Create Shortcut to Container File Manager (2026-12-29)
- [**GoKubar/Vesktop#1**](https://github.com/GoKubar/Vesktop/pull/1): Osascript for window IDs for per-app stream audio (2026-12-28)
- [**joshuathompson/baton#30**](https://github.com/joshuathompson/baton/pull/30): Write the token config atomically so concurrent runs can't co... (2026-12-15)
- [**AngelKrak/adb-qc#14**](https://github.com/AngelKrak/adb-qc/pull/14): [Minor] - Fixes inconsistency where adb discovery on macOS wo... (2026-12-11)

</td>
<td valign="top" width="50%">

#### Open / waiting (14 across 7 repos)

- [**brunodev85/winlator-app#160**](https://github.com/brunodev85/winlator-app/pull/160): input: add optional two-finger scroll and pinch-to-zoom gestures (2026-12-30)
- [**The412Banner/Bannerlator#716**](https://github.com/The412Banner/Bannerlator/pull/716): input: handle digital-only L2/R2 trigger key events (2026-12-28)
- [**HansKristian-Work/vkd3d-proton#3591**](https://github.com/HansKristian-Work/vkd3d-proton/pull/3591): vkd3d: Disable tiler_suspend_resume on PowerVR proprietary dr... (2026-12-19)
- [**EsotericSoftware/spine-runtimes#3226**](https://github.com/EsotericSoftware/spine-runtimes/pull/3226): [godot] Avoid mesh_get_surface() GPU readback on GDExtension... (2026-12-19)
- [**futomi/node-dns-sd#15**](https://github.com/futomi/node-dns-sd/pull/15): Keep discovery alive when an interface cannot send multicast (2026-12-06)
- [**Kampfkarren/selene#693**](https://github.com/Kampfkarren/selene/pull/693): bad_string_escape: allow \x, \z and \u{} in every Lua version... (2026-11-20)

</td>
</tr>
</table>

**Closed by maintainer (1):** [nikitabobko/AeroSpace#2493](https://github.com/nikitabobko/AeroSpace/pull/2493): Detect on-disk updates and offer menu bar restart (closed by @nikitabobko, 2026-12-24)

<details>
<summary>Full upstream ledger: 21 landed (2 cherry-picked), 14 open, 1 closed by maintainer, 4 external issues</summary>

#### Landed PRs by repo (21)

- **[brunodev85/winlator-app](https://github.com/brunodev85/winlator-app)** (8)
  - [#152](https://github.com/brunodev85/winlator-app/pull/152): app: add Create Shortcut to Container File Manager (2026-12-29)
  - [#148](https://github.com/brunodev85/winlator-app/pull/148): input: fix controller profile stick motion and analog triggers (2026-12-28)
  - [#143](https://github.com/brunodev85/winlator-app/pull/143): input: ignore alphabetic keyboards in isGameController (2026-12-28)
  - [#147](https://github.com/brunodev85/winlator-app/pull/147): input: add Simulate Touch Screen mode for single-finger tap and drag (2026-12-28)
  - [#146](https://github.com/brunodev85/winlator-app/pull/146): xserver: fix non-Latin and multi-char keyboard input (2026-12-28)
  - [#136](https://github.com/brunodev85/winlator-app/pull/136): vortek: split exposedDeviceExtensions on ':' to match VortekConfigDialog (2026-12-22)
  - [#109](https://github.com/brunodev85/winlator-app/pull/109): app: Updates no longer overwrite selected Box64 version (2026-12-11)
  - [#115](https://github.com/brunodev85/winlator-app/pull/115): input: captured mouse no longer drops batched samples; acceleration opt-in (2026-12-11)
- **[StevenMXZ/Winlator-Ludashi](https://github.com/StevenMXZ/Winlator-Ludashi)** (3)
  - [#852](https://github.com/StevenMXZ/Winlator-Ludashi/pull/852): Update .lnk Exec on shortcut rename and allow same-container cloning (2026-12-31)
  - [#845](https://github.com/StevenMXZ/Winlator-Ludashi/pull/845): vulkan: release JNI refs, UTF strings, and handles in GPU probes (2026-12-30)
  - [#844](https://github.com/StevenMXZ/Winlator-Ludashi/pull/844): input: route mapped controller motion events to InputControlsView (2026-12-30)
- **[AngelKrak/adb-qc](https://github.com/AngelKrak/adb-qc)** (3)
  - [#14](https://github.com/AngelKrak/adb-qc/pull/14): [Minor] - Fixes inconsistency where adb discovery on macOS works from 10:00 to 24:00, but not from 00:00 to 10:00 (2026-12-11)
  - [#11](https://github.com/AngelKrak/adb-qc/pull/11): Prefer the phone's Tailscale address when it is a tailnet peer (2026-12-09)
  - [#10](https://github.com/AngelKrak/adb-qc/pull/10): Support macOS Local Network restrictions in pairing and connecting (2026-12-09)
- **[ashmerra/wehavephones](https://github.com/ashmerra/wehavephones)** (2)
  - [#75](https://github.com/ashmerra/wehavephones/pull/75): Add stick directional tolerance and floating stick area settings ([cherry-picked `c566a75`](https://github.com/ashmerra/wehavephones/commit/c566a75ec633f0abd8b0137082fc9861a25d7496), 2026-12-31)
  - [#73](https://github.com/ashmerra/wehavephones/pull/73): gpu_image: release AHardwareBuffer ref on createImageKHR success ([cherry-picked `1e47fed`](https://github.com/ashmerra/wehavephones/commit/1e47fed746870071be399f62d7d200a63af22e59), 2026-12-29)
- **[joshuathompson/baton](https://github.com/joshuathompson/baton)** (2)
  - [#30](https://github.com/joshuathompson/baton/pull/30): Write the token config atomically so concurrent runs can't corrupt it (2026-12-15)
  - [#29](https://github.com/joshuathompson/baton/pull/29): [FIX] Replaced instances of 'localhost' with '127.0.0.1' in order to match new Spotify API security requirements - without this, the usual workflow won't run (2026-04-01)
- **[GoKubar/Vesktop](https://github.com/GoKubar/Vesktop)** (1)
  - [#1](https://github.com/GoKubar/Vesktop/pull/1): Osascript for window IDs for per-app stream audio (2026-12-28)
- **[Jgamrot/yharnam-pc](https://github.com/Jgamrot/yharnam-pc)** (1)
  - [#111](https://github.com/Jgamrot/yharnam-pc/pull/111): Co-op: Fix co-op failing with custom Tailscale path (2026-10-22)
- **[gennaro-tedesco/zathuraconf](https://github.com/gennaro-tedesco/zathuraconf)** (1)
  - [#11](https://github.com/gennaro-tedesco/zathuraconf/pull/11): Added trivial note for slight hiccup one may face if new to go packages (2025-07-30)

#### All open PRs (14)

- [kawre/leetcode.nvim#237](https://github.com/kawre/leetcode.nvim/pull/237): fix(ui): rename _buf_destory to _buf_destroy (opened 2026-10-26)
- [Kampfkarren/selene#693](https://github.com/Kampfkarren/selene/pull/693): bad_string_escape: allow \x, \z and \u{} in every Lua version that has them (opened 2026-11-20)
- [futomi/node-dns-sd#15](https://github.com/futomi/node-dns-sd/pull/15): Keep discovery alive when an interface cannot send multicast (opened 2026-12-06)
- [brunodev85/winlator-app#125](https://github.com/brunodev85/winlator-app/pull/125): app: Allow forcing a minimum Box64 version on updates (opened 2026-12-11)
- [brunodev85/winlator-app#137](https://github.com/brunodev85/winlator-app/pull/137): vortek: protocol version in create-context hello and log unknown request codes (opened 2026-12-17)
- [EsotericSoftware/spine-runtimes#3226](https://github.com/EsotericSoftware/spine-runtimes/pull/3226): [godot] Avoid mesh_get_surface() GPU readback on GDExtension slot rebuild (opened 2026-12-19)
- [HansKristian-Work/vkd3d-proton#3591](https://github.com/HansKristian-Work/vkd3d-proton/pull/3591): vkd3d: Disable tiler_suspend_resume on PowerVR proprietary driver (opened 2026-12-19)
- [The412Banner/Bannerlator#714](https://github.com/The412Banner/Bannerlator/pull/714): vulkan: release JNI local refs in enumerateExtensions (opened 2026-12-28)
- [The412Banner/Bannerlator#715](https://github.com/The412Banner/Bannerlator/pull/715): input: treat L2/R2 trigger axes as pressed in GamepadState.isPressed (opened 2026-12-28)
- [The412Banner/Bannerlator#716](https://github.com/The412Banner/Bannerlator/pull/716): input: handle digital-only L2/R2 trigger key events (opened 2026-12-28)
- [brunodev85/winlator-app#155](https://github.com/brunodev85/winlator-app/pull/155): xserver: fix external keyboard Num Lock and keypad keysym mapping (opened 2026-12-30)
- [brunodev85/winlator-app#156](https://github.com/brunodev85/winlator-app/pull/156): input: add KEY_GRAVE binding to Input Controls (opened 2026-12-30)
- [brunodev85/winlator-app#157](https://github.com/brunodev85/winlator-app/pull/157): box64: update BOX64_DYNAREC_CALLRET default and Performance preset to 2 (opened 2026-12-30)
- [brunodev85/winlator-app#160](https://github.com/brunodev85/winlator-app/pull/160): input: add optional two-finger scroll and pinch-to-zoom gestures (opened 2026-12-30)

#### External issues filed (4)

- [OPEN] [anthropics/claude-code#113860](https://github.com/anthropics/claude-code/issues/113860): [BUG] If you ctrl+o out and in from something that's turned red because it was stuck, it turns yellow again (2026-12-03)
- [CLOSED] [brunodev85/winlator-app#116](https://github.com/brunodev85/winlator-app/issues/116): Vortek: main's host rework and the shipped vortek-2.1.tzst don't speak the same protocol (2026-11-30)
- [CLOSED] [deterministic-machines/deslop-please#9](https://github.com/deterministic-machines/deslop-please/issues/9): Option to analyze for another target (e.g. `--target x86_64-pc-windows-msvc`) (2026-11-23)
- [CLOSED] [robertpsoane/ducker#113](https://github.com/robertpsoane/ducker/issues/113): Ducker should respect the DOCKER_HOST environment variable (2024-11-11)

</details>
<!-- oss-ledger:end -->

---

## Research

- **A Traditional Approach to Symbolic Piano Continuation** (`MIREX 2025, 2nd Place`, co-author, EleutherAI SOAR): 20M-parameter RWKV-7 trained from scratch that tied a 39x larger 780M transformer and beat a 60x larger 1.2B model in double-blind listening tests. [Paper](https://www.researchgate.net/publication/395541308_A_Traditional_Approach_to_Symbolic_Piano_Continuation) · [Code & weights](https://github.com/christianazinn/mirex2025)
- **A Comparative Analysis of Supportive Navigation on Movie Recommenders** (as Danysh Syed): alternative movie-recommender UI with a user study measuring reduced scrolling. [arXiv:2311.13494](https://arxiv.org/abs/2311.13494)

---

## Work

- **Larkwin Labs** (`2026`): AI & Software Developer; foundations of an offline AI coding CLI on local models.
- **FeelGoodGames** (`2024`, volunteer): Generative AI Software Engineer; adversarial probing and prompt tuning on a child-safety LLM filter.
- **Afiniti** (`2021-2023`): Data Scientist; ML models for real-time agent-caller pairing, plus automated EDA workflows.
- **DeveloperWeek 2025**: Winner, Oracle Challenge & Pliops Challenge #2 ([Caregiver](https://devpost.com/software/caregiver-ucdwz6)).

<details>
<summary>Earlier university & regional hackathons (2017-2019)</summary>

- **2nd Place**, AppCon 2019 (Telenor Microfinance Bank)
- **2nd Place**, International Fishackathon 2018 (Hackernest)
- **1st Place**, Pseudocode & Logic Building (`Habib Code.Play() 2.0 / 3.0`)
- **2nd Place**, Process Hackathon (`ProCom 2019`)
- **Finalist**, Speed Programming (`ProCom 2019`)
- **Finalist**, IBA Data Science Hackathon (`2019`)
- **2nd Place**, Speed Programming (`CodeFest 2017`)

</details>

---

[danyshs.work](https://www.danyshs.work) · `NixOS / Neovim / local GGUFs`
