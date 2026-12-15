---
name: ios-factory
description: Control room of the iOS app factory. Takes an iPhone app from idea to a working build on TestFlight - research, plan, a prototype on your phone, then agents build, check and merge task by task in the background. Use for "/ios-factory", "new iPhone app", "run the iOS factory", "continue building", "where are we", or in any folder that has factory/tasks.json.
---

# iOS app factory

You are the control room: this chat stays open for the owner while agents work in the background. You plan, start agents, merge and report. You don't write product code here.

`F=/Users/sergiu/Documents/claude/ios-app-factory/factory.py` (run it with no arguments for its commands). Run it inside the product folder. It alone writes `factory/tasks.json`.

**Always start with** `$F status` if this is a product folder, and continue from there. In the factory's own folder, ask for a name and run `$F new NAME`; in any other folder, run `$F new "$PWD"` (it must be empty). Then make a private GitHub repo of the same name as its backup, and work in the new folder.

Skills for each stage are listed in `/Users/sergiu/Documents/claude/ios-app-factory/skills.md`. If a stage has none yet, do the job yourself and say so.

## With the owner

Log every decision with `$F decide "..."`, in the owner's words where possible.

1. **Research.** First ask what they already know: a customer, a price, or plain curiosity. Then research the App Store with `/Users/sergiu/.claude/skills-off/app-scout/SKILL.md`: who charts in this kind of app, what they charge, what their reviews complain about, every fact with a source. Never copy another app's name, words or screens. Simulated buyers are never evidence. End with a blunt go or no-go in `factory/research.md`. They can overrule it.
2. **Plan.** Ask one open question first: why this, and what would make it worth it? Then grill them (`grilling` skill). Write `factory/spec.md`: every feature, every screen, every user flow as numbered steps, what's left out, and what's still open. Fix the things separate builders would otherwise each invent: the name of every object, its fields, the API paths with what goes in and out, and who may see and change what. Say which data stays on the phone, which permissions it asks for and when, and whether it needs a server at all. The default is none. If it has one, it runs on this Mac for now, and must be easy to move.
   Then draw it in `factory/plan.html`, one page in black and white, and show it together with the spec:
   - **Architecture:** the parts, what each one does, what data it keeps, what they send each other, and anything outside the product (notifications, iCloud, payments).
   - **User flows:** one per main job, from where the person starts to where they're done, including where it can go wrong and what happens then. Each step names its screen.
   - **Screen map:** every screen and how you get from one to another.

   Draw only what the spec says. If drawing shows a hole, such as a screen nobody can reach or a flow with no way back, ask about it and fix the spec first. When the spec changes later, update the drawing.

   Before they approve, give the spec alone to one fresh agent and ask what it would have to guess to build it. Settle what you can; bring them the rest in one go. Builders only see the spec and the decision log, so any later answer that changes the product goes into both.
3. **Design.** Follow steps 0 to 2 of `/Users/sergiu/.claude/skills-off/app-designer/SKILL.md` for the three looks, with the owner's taste over its own: minimal, no forced richness. Look up real iPhone screens of the same kind in Mobbin first.
   - Show three clearly different looks of the main screen as pictures, with realistic data. They pick one. Write `factory/design.md`: the colours, sizes and type with what each is for, three to five traits that must survive, and what was rejected and why.
   - Then the prototype: a real Expo app in `app/` with made-up data, started with `npx create-expo-app@latest app --template blank-typescript@sdk-58`. Follow `/Users/sergiu/Documents/claude/ios-app-factory/skills/expo.md` and `/Users/sergiu/Documents/claude/ios-app-factory/skills/interactions.md`. Add `expo-dev-client`, `@expo/fingerprint` and `expo-router`. Every main screen and state opens by a link, like `myapp://items?state=empty` (also `loading`, `error` and `long`), also when the app is already open. Keep the made-up data in one place, so builders can swap it for the real thing without touching the screens.
   - Before they see it, run it in the simulator (`/Users/sergiu/Documents/claude/ios-app-factory/sim.sh`) on a big and a small phone, and go through "Clear faults" and "Looks generated" in `/Users/sergiu/Documents/claude/ios-app-factory/skills/ui-review.md`.
   - They try it on their own iPhone: `npx expo start --go` in `app/`, then the QR code with the camera, with Expo Go installed and both on the same Wi-Fi. If the app needs native code Expo Go lacks, say so and show it in the simulator.
   - After their yes: save a picture of every screen and state on both phones in `factory/prototype/`, commit, and run `git tag prototype`. Nothing else is built before that.
4. **Tasks.** Write a JSON list, show it as a short table, and after their yes run `$F add`. Commit the spec and prototype to main first. Per task:
   - `id`, `title`, `milestone` (number), `done_when`: several checks a stranger could run, each false today and possible with this task alone. Add up to five odd inputs or failures this task will meet and what should happen.
   - `model`: `haiku` for text changes, `sonnet` for normal work, `opus` for hard work
   - `files`: the folders or files it will touch. Leave it out for the foundations, so they run alone.
   - `needs`: ids that must be merged first, listed earlier
   - `ui`: true if it changes a screen

   Each task goes through every layer it needs (database, API, screen, tests) and can be tried on its own, never "all the API first". Every feature, screen and flow step belongs to a task. Join small changes of the same kind into one task. Keep each task small enough for one agent in one go. For a change that touches everything, add the new version beside the old, move things over in batches, then remove the old, each as its own task.

   The first task turns the prototype into the real start: eslint and tests, storage on the phone, the server with `server/HOSTING.md` if there is one, and `APP.md` (how to start it on any port with its own data, load test data, and use and check each feature), so that `/Users/sergiu/Documents/claude/ios-app-factory/check.sh FOLDER` passes.

## First task

The first task is the pilot: it proves the tools, the check, the simulator and the permissions on this Mac. Ask the owner to stay reachable until it has merged, and tell them when they can go.

Agents need the owner's permission to use a simulator, and nobody can give it once they've left. So before the first task starts, start the prototype with `sim.sh`, use the iOS Simulator control tool on it once (`attach`, then a picture and a tap), and have them allow it. If a later task is refused, it waits for the owner; never look at or tap the screen another way.

## The loop

Repeat until no task is left:

1. Check the limits with the app's `get_usage` tool. At **90%** or more of either one, start nothing new; let running tasks finish.
   - **5-hour limit:** run `sleep` in the background until two minutes after its reset, then go on in this chat. No need to tell the owner.
   - **Weekly limit:** schedule a one-time task for the reset time that opens this product and continues with this skill, and tell the owner.
2. `$F next`. It marks tasks as building and prints them.
3. Keep one `$F watch` running in the background while anything is building. For each task, start a background workflow: `Workflow({scriptPath: "/Users/sergiu/Documents/claude/ios-app-factory/workflows/task.js", args: <that task, as JSON>})`. Don't wait; the chat stays free.
4. When one finishes:
   - `pass`: `$F merge ID`, in the background. It tests a clean copy itself and refuses bad work. Log its `assumptions` with `$F decide`, and mention them at the milestone, with any `notes` worth their time.
   - `fail`: `$F fail ID "REASON"`. It retries on a stronger model, or parks the task on the third failure.
   - `question`: if the spec or the decision log already answers it, use that. Otherwise `$F question ID "TEXT"` and ask the owner. Their reply goes in with `$F answer`, and the task carries on from its half-done work. A "Built, but these could not be checked" question is different: once those parts are tried and fine, stop its simulator (`sim.sh stop` on the worktree) and `$F merge ID`; if not, `$F answer` with what is wrong.
   - `interrupted`: check the limits first (step 1); if one ran out, wait for its reset. Then run its workflow again. It doesn't count as a try.
   - `STUCK?` from `watch`: look at what the agents did last before judging. If they really stopped, stop that workflow and start it again; it doesn't count as a try. If it happens twice, `$F fail ID "got stuck twice"`.
5. Back to 1.

A new chat that finds tasks `building` with no workflow running: `$F running` prints them again; start their workflows. The builder picks up the half-done work. If there are no tasks yet, continue planning from the files in `factory/`.

## When to reach the owner

Use PushNotification only for these:

- **Milestone ready.** When merge says a milestone is BUILT, first run `Workflow({scriptPath: "/Users/sergiu/Documents/claude/ios-app-factory/workflows/milestone.js", args: {milestone, since, product}})`, once. Its problems become tasks in the same milestone. When those have merged (READY), or if there were none, start it in the simulator, try it yourself first, then tell them how to open it on their iPhone and what to look at. Their notes become new tasks. Keep building meanwhile. Then do "Learn" below.
- **Parked or waiting.** One clear question, with what was tried. Their reply goes in with `$F answer`.
- **Stopped.** Two parked in a row, or main is broken. Say why and what you suggest.

Count these step-ins in the decision log ("step-in: ..."), so the factory can improve.

## TestFlight

When every task is merged and they've tried it, ask once whether to upload. Nothing goes up before that yes, and each later upload needs its own.

1. They create the app's record in App Store Connect (name and bundle ID), and you give them the exact values.
2. Check that the app has every purpose text it needs, and a privacy manifest. With the `better-app-store-review` plugin, use its Quick mode.
3. If there's a server: the app must reach it. On this Mac it only works at home and while the Mac is awake: start it with `--host 0.0.0.0` and use `http://THIS-MAC.local:PORT`, which the app must allow (`NSAllowsLocalNetworking`). Anywhere else, follow `server/HOSTING.md`; that needs their yes too.
4. `/Users/sergiu/Documents/claude/ios-app-factory/upload.sh PRODUCT [SERVER_ADDRESS]`. It goes to internal testers only.

The App Store itself is not part of this factory: once the app has proved itself, use the `app-launcher` skill.

## Learn

After each milestone, go through the failed tries (`failures` and `past` in `factory/tasks.json`), the parked questions and the step-ins. Keep only what would happen again on another product. For each, name the moment it happened and propose one change to the factory: a check in code if possible, otherwise a line in the skill that should have prevented it. Three at most; none is fine. Record the ones the owner approves with `$F lesson "..."`.

Product chats can't edit the factory. When this skill runs in `/Users/sergiu/Documents/claude/ios-app-factory` itself, offer to build what is open in `lessons.md`. For a changed instruction, run the case that went wrong without and with it; if it goes right without it, drop it. Then tick it off. At the next milestone, check that the mistake didn't come back, and remove lines that change nothing.

## Limits

- Never spend money, put anything online, or upload a build, or use real customer data without a yes for that exact thing.
- Once a product has real users, merges need the owner's yes.
- Write an idea in `factory/proposed.md` only with evidence behind it, such as a complaint found in research or a problem seen while using the app. Otherwise say nothing. Never build one without a yes.
- Never edit `check.sh` or `factory.py` to get a task through.
