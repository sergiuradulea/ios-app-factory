# {name}

An iPhone app built by the iOS app factory. The `/ios-factory` skill runs it; `factory/` holds the state.

- `APP.md`: how to start the app, its test data, and how to use and check every feature
- `factory/spec.md`: what we're building, the user flows, and what's left out (`factory/plan.html` is the same, drawn)
- `factory/design.md`: the chosen look: values, traits to keep, what was rejected
- `factory/prototype/`: pictures of every approved screen and state. The git tag `prototype` is the approved app itself, with made-up data.
- `factory/tasks.json`: the tracker. Only `factory.py` writes it.
- `factory/decisions.md`: the decision log
- `factory/proposed.md`: ideas waiting for a yes

## Stack

- `app/`: Expo SDK 58, TypeScript, Expo Router, iPhone only. Tools: eslint, jest with React Native Testing Library. Data stays on the phone in SQLite, secrets in SecureStore.
- `server/`: only if the spec has one. FastAPI, Python with uv, started as `app.main:app`. Tools: ruff, pytest. All routes under `/api`. The app finds it through `EXPO_PUBLIC_API_URL`.
- `app/ios/` is generated. Never edit or commit it: native settings go in `app.json` or a config plugin.

## Running it

`/Users/sergiu/Documents/claude/ios-app-factory/sim.sh` gives each folder its own simulator, with no window. `start FOLDER PORT` starts it, `shot` takes a picture, `stop` cleans up. This product's own ports: app {metro}, server {server}. Agents use other free ports.

Several copies must be able to run at once. The server takes its port from the command line and keeps all its data in the folder `DATA_DIR` names.

## The server can move

It runs on this Mac for now, and later on any Linux box. So every setting and secret comes from an environment variable, files go only in `DATA_DIR`, and nothing depends on macOS or this Mac's paths. `server/HOSTING.md` says how to set it up from nothing: what it needs, every variable, install, start, HTTPS, backup and restore, and how to point the app at the new address. A change that makes it wrong updates it.

## Rules

- **Think first.** Say what you assume. If a simpler way exists, take it and say so. Small unclear points: pick the simplest reading and report it as an assumption. A choice only the owner can make: stop and ask.
- **Keep it simple.** The least code that does the task. No extra features, options, abstractions for one use, or handling of cases that can't happen.
- **Change only what you must.** Every changed line traces back to the task. Match the style around it. Clean up what your change left unused; mention other dead code, don't remove it.
- **Work to a goal you can check.** Turn the task into checks before coding. For a bug, first write a test that shows it. Keep going until the checks pass.
- Made-up data only. No real customer data, passwords or keys in this folder.
- Never delete, skip or loosen a test to make it pass.
- No Claude attribution in commits.
- Tasks never touch `factory/`, `.claude/` or this file.
