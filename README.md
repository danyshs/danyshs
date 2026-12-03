### Danysh S

AI & systems engineer. I like getting small models and non-native graphics stacks to run on hardware they had no business on.

Currently curious about: **local-only inference**, **driver archaeology on PowerVR GPUs**, hard gates on coding agents rather than polite prompts

---

## What I'm building & breaking

- **[Carty](https://github.com/danyshs/carty)** (`Dart / C++ FFI / LiteRT-LM`)
  Turns a phone walk-through video into an overhead D&D map, fully offline. First try at asking an LLM to draw the rooms: 41 identical walls at ~50 s/frame. Geometry went back to classical CV (`ARCore VIO + occupancy fusion`), and on-device Gemma 4 E2B (`~6 s load, ~2.44 GiB resident`) became the corrector: sparse, reviewable commits on low-confidence regions, never the author of geometry

- **[Winlator on a PowerVR phone](https://github.com/danyshs/winlator-powervr-casestudy)** (`C / Mesa Zink / Vulkan`)
  Dragging Windows games (*Mewgenics*, *Slay the Spire 2*) onto a Pixel 11 Pro XL, whose Tensor G6 moved to an Imagination PowerVR GPU the stack had never been tuned for. Stacked black-screen faults, isolated one numbered one-change APK build at a time. 4 Mesa 22.2.5 patches; about 90 tests, 77 of them just for the FPS counter. Mewgenics renders and plays on the GPU. Case study public, patches going upstream

- **[agent-kit](https://github.com/danyshs/agent-kit)** (`Python / hooks / trajectory evals`)
  Guardrails and eval harnesses, built from watching coding agents guess, call exit 0 proof, and burn budget unattended. Hooks that refuse sub-agent launches over budget, evals that grade tool-call traces, gates that fail on a skipped test. Green in CI on every push

- **[DualSense-Probe-Android](https://github.com/danyshs/DualSense-Probe-Android)** (`Kotlin / Compose / USB HID`)
  A raw `joy.cpl` for PS5 controllers on Android: the standard InputService route side-by-side with direct USB HID interface claiming, so you can prove whether Android swallowed a mute button, a headphone-jack detect, or two-finger touchpad input

- **[Clean Haul](https://github.com/danyshs/clean-haul)** (`TypeScript / Cloudflare Workers / Postgres`)
  Two-party chain-of-custody ledger for septic trucks in Tamarindo, Costa Rica (`K-Dub Hacks 2026`): a haul only counts when the treatment plant confirms the received volume. State is never mutated, only re-derived from an append-only event log, so drivers cannot certify their own drop-offs and missing volumes stay `Unknown` instead of silently becoming `0`

---

## Upstream & research

- **A Traditional Approach to Symbolic Piano Continuation** (`MIREX 2025, co-author, EleutherAI SOAR · 2nd Place`): a 20M-parameter RWKV-7 trained from scratch that tied a 39x larger 780M transformer and beat a 60x larger 1.2B model in double-blind listening. [Paper](https://www.researchgate.net/publication/395541308_A_Traditional_Approach_to_Symbolic_Piano_Continuation) · [Code & weights](https://github.com/christianazinn/mirex2025)
- **A Comparative Analysis of Supportive Navigation on Movie Recommenders** (as Danysh Syed): an alternative UI that cuts endless recommendation scrolling. [arXiv:2311.13494](https://arxiv.org/abs/2311.13494)

- **Merged fixes in the wild, with thanks to their maintainers:**
  - [Jgamrot/yharnam-pc #111](https://github.com/Jgamrot/yharnam-pc/pull/111): Bloodborne PC co-op hosting fell back to a raw LAN IP whenever Tailscale lived outside `Program Files`; added PATH and adapter-route discovery, with unit tests.
  - [joshuathompson/baton #29](https://github.com/joshuathompson/baton/pull/29): Spotify CLI OAuth broke when `localhost` callbacks were rejected; moved the auth flow to `127.0.0.1`.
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

`Kitchener, ON` · [danyshs.work](https://www.danyshs.work) · `NixOS / Neovim / local GGUFs`
