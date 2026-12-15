#!/usr/bin/env python3
"""The factory's tracker and merge check. Run it inside a product folder.

  factory.py new NAME            make a product folder next to this one
  factory.py add FILE.json       load the approved tasks
  factory.py next                start every task that can run now, print them as JSON
  factory.py running             print the tasks being built again, to restart them in a new chat
  factory.py question ID "TEXT"  save a question for the owner; the task waits for the answer
  factory.py fail ID "REASON"    record a failed try (third one parks the task)
  factory.py merge ID            test a clean copy, merge only if it passes
  factory.py watch               wait, and speak up if a building task stops changing (run in the background)
  factory.py answer ID "TEXT"    answer a parked or waiting task and put it back in the queue
  factory.py resume              test main again and lift a stop
  factory.py decide "TEXT"       add a line to the decision log
  factory.py lesson "TEXT"       note an approved change to the factory itself
  factory.py status              where things stand
"""
import contextlib, fcntl, json, os, re, shutil, subprocess, sys, tempfile, time, zlib
from datetime import date
from pathlib import Path

HOME = Path(__file__).resolve().parent
CHECK = HOME / "check.sh"
CHECK_TIMEOUT = 20 * 60
MAX_PARALLEL = 3
STUCK_AFTER = 60  # minutes without a file changing
POLL = 60
CONFLICT = "conflict"
MAX_TRIES = 3  # the first try and two fixes
MODELS = ["haiku", "sonnet", "opus"]


class Stop(Exception):
    """Something is wrong that isn't the task's fault."""


def git(*args, cwd=None, ok=False):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode and not ok:
        raise Stop(f"git {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
    return r if ok else r.stdout.strip()


def product():
    root = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")).parent
    if not (root / "factory/tasks.json").exists():
        raise Stop("not a factory product: no factory/tasks.json here")
    if git("branch", "--show-current", cwd=root) != "main":
        raise Stop(f"{root} must be on main")
    return root


@contextlib.contextmanager
def lock(root, name):
    with open(root / ".git" / f"factory-{name}.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def load(root):
    return json.loads((root / "factory/tasks.json").read_text())


@contextlib.contextmanager
def change(root, message):
    """Edit the state under a lock, then commit it."""
    with lock(root, "state"):
        state = load(root)
        yield state
        path = root / "factory/tasks.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")
        os.replace(tmp, path)
        git("add", "factory", cwd=root)
        git("commit", "-qm", f"factory: {message}", "--", "factory", cwd=root, ok=True)


def find(state, id):
    for t in state["tasks"]:
        if t["id"] == id:
            return t
    raise Stop(f"no task {id}")


def expect(task, *statuses):
    if task["status"] not in statuses:
        raise Stop(f"{task['id']} is {task['status']}, not {' or '.join(statuses)}")


def overlap(a, b):
    """No file list means the task may touch anything, so it runs alone."""
    if not a or not b:
        return True
    parts = [(Path(x).parts, Path(y).parts) for x in a for y in b]
    return any(x[: len(y)] == y or y[: len(x)] == x for x, y in parts)


def log(root, text):
    with open(root / "factory/decisions.md", "a") as f:
        f.write(f"- {date.today()}: {text}\n")


# --- commands ---------------------------------------------------------------

def new(name):
    root = Path(name).expanduser().resolve() if "/" in name else HOME.parent / name
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", root.name):
        raise Stop("use lowercase letters, digits and dashes for the name")
    root.mkdir(exist_ok=True)
    if {p.name for p in root.iterdir()} - {".DS_Store", ".git"}:  # a folder you made is fine while empty
        raise Stop(f"{root} is not empty")
    n = zlib.crc32(root.name.encode()) % 500
    server, metro = 8600 + n, 19100 + n
    files = {
        ".gitignore": ".worktrees/\n.DS_Store\nnode_modules/\ndist/\n.expo/\napp/ios/\napp/android/\nexpo-env.d.ts\n.venv/\n__pycache__/\n*.db\n.env\n",
        "CLAUDE.md": (HOME / "product-claude.md").read_text()
            .replace("{name}", root.name).replace("{server}", str(server)).replace("{metro}", str(metro)),
        "factory/tasks.json": json.dumps({"halted": None, "parked_in_a_row": 0, "green": None,
                                           "starts": {}, "reviewed": [], "tasks": []}, indent=2) + "\n",
        "factory/decisions.md": "# Decisions\n\n",
        "factory/proposed.md": "# Proposed\n\nIdeas with evidence behind them. Nothing here gets built without a yes.\n",
        ".claude/settings.json": json.dumps({"permissions": {"additionalDirectories": [str(HOME)], "deny": [
            f"Edit(/{HOME}/**)", "Edit(/factory/tasks.json)"]}}, indent=2) + "\n",
        ".claude/launch.json": json.dumps({"version": "0.0.1", "configurations": [
            {"name": "server", "runtimeExecutable": "uv", "port": server, "runtimeArgs":
                ["run", "--directory", "server", "uvicorn", "app.main:app", "--reload", "--port", str(server)]}]}, indent=2) + "\n",
    }
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
    (root / ".claude/skills").mkdir()
    (root / ".claude/skills/ios-factory").symlink_to(HOME / ".claude/skills/ios-factory")
    git("init", "-q", "-b", "main", cwd=root)
    git("add", "-A", cwd=root)
    git("commit", "-qm", "New product", cwd=root)
    print(root)


def add(path):
    root, tasks = product(), json.loads(Path(path).read_text())
    with change(root, f"add {len(tasks)} tasks") as state:
        ids = {t["id"] for t in state["tasks"]}
        for t in tasks:
            missing = {"id", "title", "done_when", "model", "milestone"} - t.keys()
            if missing:
                raise Stop(f"{t.get('id', t)}: missing {', '.join(sorted(missing))}")
            if not re.fullmatch(r"[A-Za-z0-9-]+", t["id"]) or t["id"] in ids:
                raise Stop(f"bad or repeated id: {t['id']}")
            if t["model"] not in MODELS:
                raise Stop(f"{t['id']}: model must be one of {', '.join(MODELS)}")
            for need in t.get("needs", []):
                # Needs must already be listed, which also rules out circles.
                if need not in ids:
                    raise Stop(f"{t['id']} needs {need}, which isn't listed before it")
            ids.add(t["id"])
            state["tasks"].append({
                "id": t["id"], "title": t["title"], "done_when": t["done_when"], "model": t["model"],
                "milestone": t["milestone"], "ui": bool(t.get("ui")), "files": t.get("files", []),
                "needs": t.get("needs", []), "status": "todo", "failures": [], "answers": [], "past": [], "question": ""})
    print(f"{len(tasks)} tasks added")


def brief(root, t):
    """Everything the task workflow needs, as its arguments."""
    tree = root / ".worktrees" / t["id"]
    step = MODELS.index(t["model"]) + len(t["failures"])
    return {**t, "planned_model": t["model"], "model": MODELS[min(step, len(MODELS) - 1)],
            "dir": str(tree), "notes": f"{tree}.md", "product": str(root), "check": f"{CHECK} {tree}"}


def running():
    root = product()
    tasks = [brief(root, t) for t in load(root)["tasks"] if t["status"] == "building"]
    print(json.dumps(tasks, indent=2, ensure_ascii=False))


def next_():
    root, started = product(), []
    with change(root, "start tasks") as state:
        if state["halted"]:
            raise Stop(f"stopped: {state['halted']}")
        merged = {t["id"] for t in state["tasks"] if t["status"] == "merged"}
        running = [t for t in state["tasks"] if t["status"] == "building"]
        for t in state["tasks"]:
            if len(running) >= MAX_PARALLEL:
                break
            if t["status"] != "todo" or not set(t["needs"]) <= merged:
                continue
            if any(overlap(t["files"], r["files"]) for r in running):
                continue
            tree = root / ".worktrees" / t["id"]
            if not tree.exists():
                git("worktree", "prune", cwd=root)
                has = git("rev-parse", "-q", "--verify", f"task/{t['id']}", cwd=root, ok=True).returncode == 0
                git("worktree", "add", "-q", str(tree), *([f"task/{t['id']}"] if has else ["-b", f"task/{t['id']}"]), cwd=root)
            t["status"] = "building"
            running.append(t)
            state["starts"].setdefault(str(t["milestone"]), git("rev-parse", "main", cwd=root))
            started.append(brief(root, t))
    print(json.dumps(started, indent=2, ensure_ascii=False))


def record_failure(root, id, reason):
    with change(root, f"{id} failed a try") as state:
        t = find(state, id)
        expect(t, "building")
        t["failures"].append(reason[-4000:])
        t["status"] = "todo" if len(t["failures"]) < MAX_TRIES else "parked"
        if t["status"] == "parked":
            state["parked_in_a_row"] += 1
            if state["parked_in_a_row"] >= 2:
                state["halted"] = "two tasks in a row got stuck"
        print(f"{id}: try {len(t['failures'])} of {MAX_TRIES} failed, now {t['status']}")
        if state["halted"]:
            print(f"STOPPED: {state['halted']}")


def same_code(root, a, b):
    return git("diff", "--quiet", a, b, "--", ".", ":!factory", cwd=root, ok=True).returncode == 0


def run_check(root, branch=None):
    """Test main, plus a branch if given, in a clean copy. Returns None or the error text."""
    tmp = Path(tempfile.mkdtemp(prefix="factory-"))
    copy = tmp / "copy"
    try:
        git("worktree", "add", "-q", "--detach", str(copy), "main", cwd=root)
        if branch:
            r = git("merge", "-q", "--no-edit", branch, cwd=copy, ok=True)
            if r.returncode:
                return CONFLICT
        # A new session, so a timeout also ends what the tests started.
        p = subprocess.Popen([str(CHECK), str(copy)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, start_new_session=True)
        try:
            out, _ = p.communicate(timeout=CHECK_TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, 9)
            p.communicate()
            return f"the check took longer than {CHECK_TIMEOUT // 60} minutes"
        return out[-4000:] or "the check failed without output" if p.returncode else None
    finally:
        git("worktree", "remove", "--force", str(copy), cwd=root, ok=True)
        shutil.rmtree(tmp, ignore_errors=True)


def main_is_green(root):
    """Main only needs testing again if its code changed outside a checked merge."""
    if not (root / "server").exists() and not (root / "app").exists():
        return True
    green = load(root)["green"]
    if green and same_code(root, green, "main"):
        return True
    if not any(t["status"] == "merged" for t in load(root)["tasks"]):
        return True  # main is still the prototype; the first merge checks it together with its task
    error = run_check(root)
    with change(root, "check main") as state:
        state["green"] = None if error else git("rev-parse", "main", cwd=root)
        if error:
            state["halted"] = "main is broken"
            print(error)
    return not error


def merge(id):
    root, branch = product(), f"task/{id}"
    tree = root / ".worktrees" / id
    with lock(root, "merge"):
        expect(find(load(root), id), "building", "waiting")  # waiting: built, then checked by hand
        if git("status", "--porcelain", cwd=tree):
            return record_failure(root, id, "work was left uncommitted")
        changed = git("diff", "--name-only", f"main...{branch}", cwd=root).splitlines()
        if not changed:
            return record_failure(root, id, "nothing was changed")
        guarded = [f for f in changed if f.startswith(("factory/", ".claude/")) or f == "CLAUDE.md"]
        if guarded:
            return record_failure(root, id, f"changed files a task may not touch: {', '.join(guarded)}")
        gone = git("diff", "--name-only", "--diff-filter=D", "-M", f"main...{branch}", cwd=root).splitlines()
        gone = [f for f in gone if re.search(r"(^|/)(tests?|__tests__)/|(^|/)test_|[._]test\.", f)]
        if gone:
            return record_failure(root, id, f"deleted tests: {', '.join(gone)}")
        if not main_is_green(root):
            raise Stop("stopped: main is broken, so nothing was merged")
        tested_main, tested_branch = git("rev-parse", "main", cwd=root), git("rev-parse", branch, cwd=root)
        error = run_check(root, branch)
        if error == CONFLICT:  # another task got there first, so it costs no try
            with change(root, f"{id} must merge main") as state:
                find(state, id)["status"] = "todo"
            return print(f"{id} clashes with what merged before it; back in the queue, no try lost")
        if error:
            return record_failure(root, id, error)
        if not same_code(root, tested_main, "main"):
            raise Stop("main changed during the test; run merge again")
        # Merge the exact commit that was tested, not whatever the branch points at now.
        with change(root, f"{id} merged") as state:
            t = find(state, id)
            git("merge", "-q", "--no-ff", "-m", f"{id}: {t['title']}", tested_branch, cwd=root)
            t["status"] = "merged"
            state["green"] = git("rev-parse", "main", cwd=root)
            state["parked_in_a_row"] = 0
            number = t["milestone"]
            ready = all(x["status"] == "merged" for x in state["tasks"] if x["milestone"] == number)
            first = ready and number not in state["reviewed"]
            if first:
                state["reviewed"].append(number)
        git("worktree", "remove", "--force", str(tree), cwd=root, ok=True)
        git("branch", "-D", branch, cwd=root, ok=True)
    print(f"{id} merged")
    if first:
        print(f"MILESTONE {number} BUILT, review it since {state['starts'][str(number)]}")
    elif ready:
        print(f"MILESTONE {number} READY for the owner")
    if git("remote", cwd=root) and git("push", "-q", "origin", "main", cwd=root, ok=True).returncode:
        print("backup to GitHub failed; the merge itself is fine")


def fail(id, reason):
    record_failure(product(), id, reason)


def question(id, text):
    with change(product(), f"{id} has a question") as state:
        t = find(state, id)
        expect(t, "building")
        t["status"], t["question"] = "waiting", text
    print(f"{id} is waiting for an answer")


def answer(id, text):
    root = product()
    log(root, f"{id}: {text}")
    with change(root, f"{id} answered") as state:
        t = find(state, id)
        expect(t, "parked", "waiting")
        t["answers"].append(f"{t['question']} -> {text}" if t["question"] else text)
        if t["status"] == "parked":
            t["past"] += t["failures"]  # kept for the lessons at the milestone
            t["failures"] = []
            state["parked_in_a_row"] = 0
            if state["halted"] != "main is broken":
                state["halted"] = None
        t["status"], t["question"] = "todo", ""
    print(f"{id} is back in the queue")


def last_change(tree):
    skip, newest = {"node_modules", ".venv", ".git", "dist", "__pycache__"}, 0
    for folder, dirs, files in os.walk(tree):
        dirs[:] = [d for d in dirs if d not in skip]
        for f in files:
            with contextlib.suppress(OSError):
                newest = max(newest, os.stat(os.path.join(folder, f)).st_mtime)
    return newest, git("rev-parse", "HEAD", cwd=tree, ok=True).stdout


def watch():
    """Counts minutes itself, so time with the Mac asleep doesn't count."""
    root, seen, idle = product(), {}, {}
    while building := [t["id"] for t in load(root)["tasks"] if t["status"] == "building"]:
        for id in building:
            now = last_change(root / ".worktrees" / id)
            idle[id] = idle.get(id, 0) + 1 if seen.get(id) == now else 0
            seen[id] = now
            if idle[id] >= STUCK_AFTER:
                print(f"STUCK? {id}: no file changed for {STUCK_AFTER} minutes")
                return
        idle = {id: n for id, n in idle.items() if id in building}
        time.sleep(POLL)
    print("nothing is building")


def lesson(text):
    with open(HOME / "lessons.md", "a") as f:
        f.write(f"- [ ] {date.today()}, {product().name}: {text}\n")


def resume():
    root = product()
    with lock(root, "merge"):
        if not main_is_green(root):
            raise Stop("main is still broken")
    with change(root, "resume") as state:
        state["halted"], state["parked_in_a_row"] = None, 0
    print("running again")


def decide(text):
    root = product()
    log(root, text)
    with change(root, "decision"):
        pass


def status():
    root = product()
    state = load(root)
    if state["halted"]:
        print(f"STOPPED: {state['halted']}")
    for t in state["tasks"]:
        extra = f"  try {len(t['failures']) + 1}" if t["failures"] and t["status"] != "parked" else ""
        print(f"{t['milestone']}  {t['id']:<6} {t['status']:<9} {t['model']:<7} {t['title']}{extra}")
        if t["status"] == "parked":
            print(f"     last error: {t['failures'][-1].strip().splitlines()[-1]}")
        if t["status"] == "waiting":
            print(f"     question: {t['question']}")
    decisions = [x for x in (root / "factory/decisions.md").read_text().splitlines() if x.startswith("- ")]
    if decisions:
        print("\nLast decisions\n" + "\n".join(decisions[-5:]))


COMMANDS = {"new": new, "add": add, "next": next_, "running": running, "question": question, "fail": fail, "merge": merge, "answer": answer,
            "resume": resume, "watch": watch, "lesson": lesson, "decide": decide, "status": status}


def main(argv):
    if not argv or argv[0] not in COMMANDS:
        print(__doc__)
        return 2
    try:
        COMMANDS[argv[0]](*argv[1:])
    except (Stop, TypeError, OSError, json.JSONDecodeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
