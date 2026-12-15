# iOS app factory

**From idea to an iPhone app on TestFlight. I plan and approve; agents build, check and merge.**

The factory is a chain of skills, scripts and agent workflows for [Claude Code](https://claude.com/claude-code). I spend my time on the parts that need a person: why the app should exist, what it does, and how it looks and feels. Agents then build it task by task in the background, each in its own simulator. They review each other's work and merge only what passes every check. They contact me only when they need a decision.

Stack for apps: Expo (SDK 58), React Native and Expo Router, with SQLite on the phone. A server is added only if the app needs one, and it runs on this Mac until the idea is proven. Everything runs locally on a Mac.

This is a separate copy of [web-app-factory](https://github.com/sergiuradulea/web-app-factory), adapted for iPhone apps.

---

## Contents

- [Before you start](#before-you-start)
- [Setup](#setup)
- [How it works](#how-it-works)
- [One task, start to finish](#one-task-start-to-finish)
- [Simulators without windows](#simulators-without-windows)
- [The life of a task](#the-life-of-a-task)
- [The merge check](#the-merge-check)
- [TestFlight](#testflight)
- [When it reaches me](#when-it-reaches-me)
- [What's in this repo](#whats-in-this-repo)
- [Status](#status)
- [Credits](#credits)

---

## Before you start

The factory is not an app you run on its own. It is a skill, a few scripts and agent workflows that **[Claude Code](https://claude.com/claude-code)**, Anthropic's coding agent, follows. It is built for the Claude desktop app on a Mac, because the control room uses the app's background workflows, its usage meter and phone notifications.

### What you need

| What | What it's for | How to get it |
|---|---|---|
| Claude Code, on a paid Claude plan | Runs everything. Agents use Haiku, Sonnet and Opus, and the factory pauses at 90% of your usage limits | [claude.com/claude-code](https://claude.com/claude-code), then the desktop app |
| A Mac | Everything runs locally | |
| git and the GitHub CLI, signed in | One repo per product, with a private GitHub backup | `brew install git gh`, then `gh auth login` |
| Python 3 and [uv](https://docs.astral.sh/uv/) | `factory.py` (standard library only), the product's server and its tests | `brew install uv` |
| Node.js | The product's app (Expo) | `brew install node` |
| Xcode, with an iOS simulator | Native builds and a simulator per task. Open Xcode once after every update, or its tools stop working | Mac App Store, then `sudo xcodebuild -runFirstLaunch` |
| CocoaPods | Native dependencies for the build | `brew install cocoapods` |
| Expo Go on your iPhone | Trying the prototype on your own phone | App Store |
| The Claude Code iOS Simulator tool | Agents tap through the app and take screenshots. You allow it once, before you leave the agents alone | Built into the Claude desktop app |
| Apple Developer Program | TestFlight uploads only | [developer.apple.com](https://developer.apple.com/programs/), and sign in to Xcode |
| [Mobbin](https://mobbin.com) account, connected to Claude | Real screens from shipped apps, looked up before any design | A Mobbin plan, then add the Mobbin connector in Claude |

### Skills it calls

The control room uses these at certain stages. Without one, it does that step itself.

| Skill | Stage | Where from |
|---|---|---|
| `grilling` (with `grill-me`) | The planning interview | [mattpocock/skills](https://github.com/mattpocock/skills), copied into `~/.claude/skills/` |
| `ponytail` | Builders and fixers: smallest change that works | Claude Code plugin from [dietrichgebert/ponytail](https://github.com/dietrichgebert/ponytail) |
| `better-app-store-review` | App Review check before an upload | Claude Code plugin from [kbcrtz/better-app-store-review](https://github.com/kbcrtz/better-app-store-review) |
| `app-scout`, `app-designer`, `paywall-designer`, `app-launcher` | App Store research, the three looks, paywalls, the App Store launch | The owner's own skills, not public. The control room does these steps itself without them |

---

## Setup

1. **Clone it next to where your products will live.**

   ```bash
   git clone https://github.com/sergiuradulea/ios-app-factory ~/Documents/claude/ios-app-factory
   ```

2. **Fix the paths if you're not the owner.** The skill and workflows use absolute paths (`/Users/sergiu/Documents/claude/ios-app-factory`). If yours differ, replace them:

   ```bash
   cd ~/Documents/claude/ios-app-factory && grep -rl "/Users/sergiu/Documents/claude" --exclude-dir=.git . | xargs sed -i '' "s#/Users/sergiu/Documents/claude#$HOME/Documents/claude#g"
   ```

   For TestFlight, also set your Apple team ID: `export APPLE_TEAM_ID=XXXXXXXXXX` in `~/.zshrc`.

3. **Make the command work from any folder.**

   ```bash
   ln -s ~/Documents/claude/ios-app-factory/.claude/skills/ios-factory ~/.claude/skills/ios-factory
   ```

4. **Check it works.**

   ```bash
   cd ~/Documents/claude/ios-app-factory && uv run --no-project --with pytest pytest -q
   ```

5. **Start a product.** Open a chat in the Claude desktop app and type `/ios-factory`. Auto permission mode keeps the agents from waiting on you for every command.

| Where you open the chat | What happens |
|---|---|
| In this folder | It asks for a name and creates the product in a new folder next to this one |
| In an empty folder you made | The product is set up right there |
| In an existing product's folder | It picks up where it left off |

The first task is a pilot that proves the tools on your Mac, so stay reachable until it has merged.

---|---|
| In this folder | It asks for a name and creates the app in a new folder next to this one |
| In an empty folder you made | The app is set up right there |
| In an existing app's folder | It picks up where it left off |

Every app gets its own git repo, with a private GitHub backup.

---

## How it works

Four stages happen with me; the rest runs on its own.

<img src="docs/how-it-works.svg" alt="How it works" width="100%">

**Research.** The App Store: who charts in this kind of app, what they charge, and what their reviews complain about, each fact with a source. Simulated buyers don't count as evidence. It ends with a blunt go or no-go, which I can overrule.

**Plan.** One open question first, then a grilling session. The result is `factory/spec.md`: every feature, screen and user flow, which data stays on the phone, which permissions the app asks for and when, and whether it needs a server at all (by default it doesn't). It is drawn in `factory/plan.html` as architecture, user flows and a screen map. Before I approve it, a fresh agent reads the spec alone and lists what it would have to guess.

**Design.** Three clearly different looks of the main screen as pictures, with real references from Mobbin. I pick one, and its rules go into `factory/design.md`. Then the prototype: a real Expo app with made-up data, which I open on my own iPhone with Expo Go. Every screen and state (empty, loading, error, very long text) opens by a link. Once I say yes, a picture of every screen on a big and a small phone is saved and the commit is tagged `prototype`.

**Tasks.** Each task goes through every layer it needs and can be tried on its own. Each has a model (`haiku`, `sonnet` or `opus`), the files it touches, what it needs first, and a "done when" list of checks a stranger could run. The first task turns the prototype into the real app: tests, storage on the phone, and an `APP.md` explaining how to run and check every feature.

---

## One task, start to finish

Every task runs as one workflow (`workflows/task.js`) in its own git worktree.

<img src="docs/task.svg" alt="One task" width="100%">

- A reviewer can only block with proof: the line, the steps, or what the screen showed.
- Small text-only tasks get one light reviewer.
- Work a reviewer was meant to try but couldn't (for example, a simulator tool that needed my permission) never counts as a pass. It waits for me instead.

---

## Simulators without windows

`sim.sh` gives each worktree its own simulator, so tasks running at once never share a phone, and nothing opens on my screen.

<img src="docs/simulators.svg" alt="Simulators without windows" width="100%">

Native builds are cached by fingerprint in `~/Library/Caches/ios-app-factory`; deleting the cache is safe. `sim.sh stop` removes the simulator and its server.

---

## The life of a task

`factory.py` is the only thing that writes `factory/tasks.json`.

<img src="docs/task-states.svg" alt="The life of a task" width="100%">

- **Model ladder:** each failed try moves the task one step up, from `haiku` to `sonnet` to `opus`.
- **Brakes:** two parked tasks in a row, or a broken main, stop the factory until I step in.
- **Recovery:** a new chat runs `factory.py running`, and builders continue from their half-done work.

---

## The merge check

Nothing reaches `main` without passing `check.sh` in a clean copy of main with the task merged in.

<img src="docs/merge-check.svg" alt="The merge check" width="100%">

Agents may never edit `check.sh` or `factory.py`. The first merge checks the prototype and the first task together, since the prototype only passes once that task is in.

---

## TestFlight

Nothing is uploaded until every task is merged, I've tried the app, and I've said yes. Every later upload needs its own yes.

<img src="docs/testflight.svg" alt="TestFlight" width="100%">

If the app has a server, it runs on this Mac for now (at home, while the Mac is awake). `server/HOSTING.md` explains how to move it to a real host once the idea is proven. The App Store itself is not part of this factory.

---

## When it reaches me

The chat stays open as a control room while agents work. I get a phone notification only for:

- **Milestone ready.** It has already been reviewed as a whole and its problems fixed, and the agent has tried it first.
- **A question,** or a task parked after three failed tries.
- **Stopped:** main is broken, or two tasks were parked in a row.

It also pauses itself at 90% of the 5-hour or the weekly usage limit, and continues after the reset.

Fixed limits: it never spends money, puts anything online, uploads a build or uses real customer data without a yes for that exact thing. Once an app has real users, every merge needs my yes. New feature ideas go to `factory/proposed.md` only with evidence, and are never built without a yes.

---

## What's in this repo

| File | What it is |
|---|---|
| [`.claude/skills/ios-factory/SKILL.md`](.claude/skills/ios-factory/SKILL.md) | The control room: stages, loop, TestFlight, when it reaches me |
| [`factory.py`](factory.py) | The tracker and the merge check (Python standard library only) |
| [`check.sh`](check.sh) | Every test an app must pass before a merge, including the native build |
| [`sim.sh`](sim.sh) | A simulator of its own for every task, with no window |
| [`upload.sh`](upload.sh), [`export.plist`](export.plist) | TestFlight upload, only after my yes |
| [`workflows/task.js`](workflows/task.js) | One try at one task: build, review, fix what the review proved |
| [`workflows/milestone.js`](workflows/milestone.js) | One review of a whole milestone |
| [`skills/`](skills/) | Short guides the agents follow: Expo, interactions, UI review on iPhone, testing, diagnosing bugs |
| [`skills.md`](skills.md) | Which skill does what, stage by stage, and public skills worth adding |
| [`product-claude.md`](product-claude.md) | The rules every new app starts with |
| [`test_factory.py`](test_factory.py) | Tests for the tracker, the merge check and the task workflow |

Tests:

```bash
uv run --no-project --with pytest pytest -q
```

---

## Status

Tried end to end on one throwaway app, a water counter, on 14–15 Dec 2026. It was built, reviewed, checked by hand in the simulator and merged, and the milestone review found no problems. The trial exposed four gaps in the factory, all fixed:

- Unchecked work no longer passes.
- The simulator permission is asked for up front.
- A task checked by hand can merge without a rebuild.
- The first merge no longer stops on the prototype.

Not tried yet: the research, planning and design stages with a real app, the prototype on my iPhone, several tasks at once, an app with a server, phone notifications, and the TestFlight upload.

---

## Credits

This factory stands on other people's work. Where text was adapted, the source file says so and keeps its license. The ideas shared with the web app factory, and how each was compared before it went in, are in [web-app-factory's research notes](https://github.com/sergiuradulea/web-app-factory/blob/main/research.md).

| Source | What we took |
|---|---|
| [Andrej Karpathy's guidelines](https://github.com/multica-ai/andrej-karpathy-skills) | The working rules in `product-claude.md`, adapted for agents that run without a person |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan | Reviews that need proof, the app guide (`APP.md`), doubting the idea after two failures, the watch for stuck agents, the learning step |
| [superpowers](https://github.com/obra/superpowers) by Jesse Vincent | Fixer and re-check rounds, one combined code and security reviewer, the milestone review, the "what would you have to guess" spec test, part of `skills/testing.md` (MIT) |
| [mattpocock/skills](https://github.com/mattpocock/skills) by Matt Pocock | `grill-me` and `grilling` for the planning interview, `skills/testing.md` (from `tdd`) and `skills/diagnosing-bugs.md` (MIT), merging main before the final check, failing on skipped tests |
| [planning-with-files](https://github.com/OthmanAdi/planning-with-files) by Othman Adi | Questions saved in the tracker, reprinting running tasks, builders resuming half-done work |
| [jakubkrehel/skills](https://github.com/jakubkrehel/skills) by Jakub Krehel | The approach of `skills/ui-review.md`, prototype states that open by link, edge-case data in UI review, the pre-flight before the first run |
| [refero_skill](https://github.com/referodesign/refero_skill) by Refero | `factory/design.md`: the chosen look's tokens, traits to keep, and what was rejected |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) by Emil Kowalski | The motion values in `skills/interactions.md` (license in `skills/`) |
| [Expo docs](https://docs.expo.dev) | The facts in `skills/expo.md`, checked against SDK 58 |
| [ponytail](https://github.com/dietrichgebert/ponytail) | "Smallest change that works" for builders and fixers |
| [better-app-store-review](https://github.com/kbcrtz/better-app-store-review) | The App Review check before an upload |
| `architecture-diagram` skill by Cocoon AI | The look of the diagrams in `docs/`, drawn by `docs/diagrams.py` (MIT) |
| [Mobbin](https://mobbin.com) | Real iPhone screens to look at before designing |
| My own skills (`app-scout`, `app-designer`, `paywall-designer`, `app-launcher`) | App Store research, the three looks, paywalls for paid apps, and the App Store launch after the factory |
