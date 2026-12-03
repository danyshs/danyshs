### Danysh S

Systems and AI engineer in Kitchener, ON. I work on local model inference, Android/C++ graphics and USB stacks, and coding-agent tooling.

---

## Projects

- **[Carty](https://github.com/danyshs/carty)** (`Dart, C++ FFI, LiteRT-LM`): Turns a phone walk-through video into an offline top-down D&D map. My first version asked an LLM to draw rooms directly and got 41 identical walls at ~50 s/frame, so I moved geometry to classical CV (`ARCore VIO` + occupancy fusion) and limited on-device Gemma 4 E2B (`~6 s` load, `~2.44 GiB` RAM) to proposing reviewable edits on low-confidence cells.
- **[Winlator PowerVR Case Study](https://github.com/danyshs/winlator-powervr-casestudy)** (`C, Mesa Zink, Vulkan`): Debugged *Mewgenics* and *Slay the Spire 2* on a Pixel 11 Pro XL (`Tensor G6`, PowerVR GPU) by isolating stacked black-screen failures one APK build at a time. I wrote 4 Mesa 22.2.5 patches and about 90 tests (77 of them just for the FPS counter), and *Mewgenics* now renders and plays on device.
- **[agent-kit](https://github.com/danyshs/agent-kit)** (`Python`): Claude Code plugins for pre-tool budget and turn caps, tool-call trace evals, and CI checks that fail when tests are skipped.
- **[DualSense-Probe-Android](https://github.com/danyshs/DualSense-Probe-Android)** (`Kotlin, Compose, USB HID`): A raw `joy.cpl` for PS5 controllers on Android, showing standard `InputService` events side-by-side with direct USB HID reports so you can see where Android drops mute, jack-detect, or touchpad input.
- **[Clean Haul](https://github.com/danyshs/clean-haul)** (`TypeScript, Cloudflare Workers, Postgres`): Two-party custody ledger for septic trucks in Tamarindo, Costa Rica (`K-Dub Hacks 2026`). Hauls settle from an append-only event log only after the treatment plant confirms received volume; drivers cannot certify their own drop-offs, and missing volumes stay `Unknown`.

---

## Research & Upstream PRs

- **A Traditional Approach to Symbolic Piano Continuation** (`MIREX 2025, 2nd Place`, co-author, EleutherAI SOAR): 20M-parameter RWKV-7 trained from scratch that tied a 39x larger 780M transformer and beat a 60x larger 1.2B model in double-blind listening tests. [Paper](https://www.researchgate.net/publication/395541308_A_Traditional_Approach_to_Symbolic_Piano_Continuation) · [Code & weights](https://github.com/christianazinn/mirex2025)
- **A Comparative Analysis of Supportive Navigation on Movie Recommenders** (as Danysh Syed): alternative movie-recommender UI with a user study measuring reduced scrolling. [arXiv:2311.13494](https://arxiv.org/abs/2311.13494)
- **Merged PRs:**
  - [Jgamrot/yharnam-pc #111](https://github.com/Jgamrot/yharnam-pc/pull/111): Fixed Bloodborne PC co-op hosting falling back to a LAN IP when Tailscale lived outside `Program Files` by adding PATH and adapter-route discovery with unit tests.
  - [joshuathompson/baton #29](https://github.com/joshuathompson/baton/pull/29): Moved Spotify CLI OAuth callbacks from `localhost` to `127.0.0.1`.
  - [gennaro-tedesco/zathuraconf #11](https://github.com/gennaro-tedesco/zathuraconf/pull/11): Go install-path documentation fix.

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
