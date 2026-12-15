"""Run: uv run --no-project --with pytest pytest -q"""
import json, os, subprocess
import pytest
import factory

TASK = {"done_when": "it works", "model": "haiku", "milestone": 1}


def sh(*a, cwd):
    return subprocess.run(a, cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def product(tmp_path, monkeypatch):
    check = tmp_path / "check.sh"  # passes unless the code has a file called broken
    check.write_text('#!/bin/bash\n[ ! -e "$1/server/broken" ] || { echo "1 failed"; exit 1; }\n')
    check.chmod(0o755)
    monkeypatch.setattr(factory, "CHECK", check)
    assert factory.main(["new", str(tmp_path / "demo")]) == 0
    monkeypatch.chdir(tmp_path / "demo")
    return tmp_path / "demo"


def run(*argv, capsys, code=0):
    capsys.readouterr()
    assert factory.main(list(argv)) == code
    out = capsys.readouterr()
    return out.out + out.err


def add(tasks, tmp_path, capsys, code=0):
    f = tmp_path / "t.json"
    f.write_text(json.dumps([{**TASK, "title": t["id"], **t} for t in tasks]))
    return run("add", str(f), capsys=capsys, code=code)


def start(capsys):
    return json.loads(run("next", capsys=capsys))


def work(product, id, path="server/a", text="x"):
    tree = product / ".worktrees" / id
    (tree / path).parent.mkdir(parents=True, exist_ok=True)
    (tree / path).write_text(text)
    sh("git", "add", "-A", cwd=tree)
    sh("git", "commit", "-qm", id, cwd=tree)
    return tree


def test_parallel_only_without_shared_files_or_open_needs(product, tmp_path, capsys):
    add([{"id": "A", "files": ["server/a"]}, {"id": "B", "files": ["server/a/x.py"]},
         {"id": "C", "files": ["server/ab"]}, {"id": "D", "files": ["web"], "needs": ["A"]}, {"id": "E"}], tmp_path, capsys)
    assert [t["id"] for t in start(capsys)] == ["A", "C"]
    work(product, "A")
    assert "A merged" in run("merge", "A", capsys=capsys)
    assert [t["id"] for t in start(capsys)] == ["B", "D"]  # three at most, and E runs alone


def test_merge_lands_on_main_and_reports_milestone(product, tmp_path, capsys):
    add([{"id": "A"}], tmp_path, capsys)
    start(capsys)
    work(product, "A")
    assert "MILESTONE 1 BUILT, review it since" in run("merge", "A", capsys=capsys)
    add([{"id": "A-fix"}], tmp_path, capsys)
    start(capsys)
    work(product, "A-fix", "server/b")
    assert "MILESTONE 1 READY" in run("merge", "A-fix", capsys=capsys)  # reviewed once, not in a loop
    assert (product / "server/a").exists() and not (product / ".worktrees/A").exists()
    assert sh("git", "status", "--porcelain", cwd=product) == ""


def test_failing_code_never_reaches_main_then_parks_and_stops(product, tmp_path, capsys):
    add([{"id": "A", "files": ["server"]}, {"id": "B", "files": ["web"]}], tmp_path, capsys)
    models = []
    for id in ("A", "B"):
        for _ in range(3):
            models += [t["model"] for t in start(capsys) if t["id"] == id]
            if not (product / ".worktrees" / id / "server/broken").exists():
                work(product, id, "server/broken")
            out = run("merge", id, capsys=capsys)
        assert "parked" in out
    assert models[:3] == ["haiku", "sonnet", "opus"]
    assert not (product / "server").exists()
    assert "two tasks in a row" in run("next", capsys=capsys, code=1)
    run("answer", "A", "drop the broken file", capsys=capsys)
    assert start(capsys)[0]["answers"] == ["drop the broken file"]


@pytest.mark.parametrize("path", ["factory/tasks.json", ".claude/settings.json", "CLAUDE.md"])
def test_tasks_cannot_touch_the_factory(product, tmp_path, capsys, path):
    add([{"id": "A"}], tmp_path, capsys)
    start(capsys)
    work(product, "A", path)
    assert "1 of 3 failed" in run("merge", "A", capsys=capsys)


def test_deleted_tests_and_loose_work_are_refused(product, tmp_path, capsys):
    add([{"id": "A"}, {"id": "B"}], tmp_path, capsys)
    start(capsys)
    work(product, "A", "server/tests/test_a.py")
    run("merge", "A", capsys=capsys)
    start(capsys)
    tree = product / ".worktrees/B"
    (tree / "loose").write_text("x")
    run("merge", "B", capsys=capsys)
    assert "uncommitted" in factory.load(product)["tasks"][1]["failures"][0]
    (tree / "loose").unlink()
    sh("git", "rm", "-q", "server/tests/test_a.py", cwd=tree)
    sh("git", "commit", "-qm", "x", cwd=tree)
    start(capsys)
    run("merge", "B", capsys=capsys)
    assert "deleted tests" in factory.load(product)["tasks"][1]["failures"][1]


def test_prototype_main_is_checked_with_the_first_task(product, tmp_path, capsys):
    add([{"id": "A"}], tmp_path, capsys)
    start(capsys)
    (product / "server").mkdir()
    (product / "server/broken").write_text("x")
    sh("git", "add", "-A", cwd=product)
    sh("git", "commit", "-qm", "prototype", cwd=product)
    tree = work(product, "A")
    sh("git", "merge", "-q", "main", cwd=tree)
    sh("git", "rm", "-q", "server/broken", cwd=tree)
    sh("git", "commit", "-qm", "fix", cwd=tree)
    assert "A merged" in run("merge", "A", capsys=capsys)


def test_broken_main_stops_everything_until_fixed(product, tmp_path, capsys):
    add([{"id": "Z"}, {"id": "A"}], tmp_path, capsys)
    start(capsys)
    work(product, "Z", "server/z")
    run("merge", "Z", capsys=capsys)
    start(capsys)
    work(product, "A")
    (product / "server/broken").write_text("x")
    sh("git", "add", "-A", cwd=product)
    sh("git", "commit", "-qm", "by hand", cwd=product)
    assert "main is broken" in run("merge", "A", capsys=capsys, code=1)
    assert factory.load(product)["tasks"][0]["failures"] == []  # not the task's fault
    assert "main is broken" in run("next", capsys=capsys, code=1)
    sh("git", "rm", "-q", "server/broken", cwd=product)
    sh("git", "commit", "-qm", "fix", cwd=product)
    run("resume", capsys=capsys)
    assert "A merged" in run("merge", "A", capsys=capsys)


def test_slow_check_is_killed(product, tmp_path, capsys, monkeypatch):
    factory.CHECK.write_text("#!/bin/bash\nsleep 30\n")
    monkeypatch.setattr(factory, "CHECK_TIMEOUT", 0.2)
    add([{"id": "A"}], tmp_path, capsys)
    start(capsys)
    work(product, "A")
    assert "failed" in run("merge", "A", capsys=capsys)


def test_bad_plans_are_refused_whole(product, tmp_path, capsys):
    assert "needs Z" in add([{"id": "A"}, {"id": "B", "needs": ["Z"]}], tmp_path, capsys, code=1)
    assert factory.load(product)["tasks"] == []


def test_workflow_script_parses():
    js = """for (const f of ['task', 'milestone']) {
      const s = require('fs').readFileSync(`workflows/${f}.js`, 'utf8').replace('export const', 'const')
      new (Object.getPrototypeOf(async function () {}).constructor)('args', 'agent', 'parallel', 'phase', 'log', s)
    }"""
    subprocess.run(["node", "-e", js], cwd=factory.HOME, check=True)


@pytest.mark.parametrize("outcome, still_open, calls, result", [("fixed", [], 3, "pass"), ("disputed", [0], 4, "pass"), ("disputed", [1, 0], 6, "pass"), ("disputed", [1, 1], 6, "fail")])
def test_findings_go_round_twice_at_most(outcome, still_open, calls, result):
    """Fixed findings go straight on; disputed ones are checked again, two rounds at most."""
    js = """const s = require('fs').readFileSync('workflows/task.js', 'utf8').replace('export const', 'const')
    const left = JSON.parse(process.argv[1]), outcome = process.argv[2], p = { where: 'a', what: 'b', proof: 'c' }, seen = []
    const agent = async (prompt, o) => { seen.push(o.label)
      if (o.label.startsWith('build')) return { summary: 's', check_passed: true, question: '', assumptions: [], new_tests: [] }
      if (o.label.startsWith('fix')) return { start_commit: 'x', check_passed: true, summary: 's', outcomes: [{ number: 1, outcome, evidence: 'e' }] }
      if (o.label.startsWith('recheck')) return { still_open: left.shift() ? [p] : [], notes: [] }
      return { problems: [p], notes: [], unconfirmed: process.argv[3] ? ['the look'] : [] } }
    const parallel = (js) => Promise.all(js.map(j => j()))
    const task = { id: 'A', model: 'sonnet', planned_model: 'sonnet', failures: [], answers: [] }
    new (Object.getPrototypeOf(async function () {}).constructor)('args', 'agent', 'parallel', 'phase', 'log', s)(task, agent, parallel, () => {}, () => {})
      .then(r => console.log(JSON.stringify([seen.length, r.result])))"""
    blocked = subprocess.run(["node", "-e", js, json.dumps(still_open), outcome, "yes"], cwd=factory.HOME, check=True, capture_output=True, text=True)
    assert json.loads(blocked.stdout)[1] == ("fail" if result == "fail" else "question")  # never a pass nobody checked
    out = subprocess.run(["node", "-e", js, json.dumps(still_open), outcome], cwd=factory.HOME, check=True, capture_output=True, text=True)
    assert json.loads(out.stdout) == [calls, result]


def test_watch_speaks_up_only_when_nothing_changes(product, tmp_path, capsys, monkeypatch):
    add([{"id": "A"}], tmp_path, capsys)
    start(capsys)
    ticks = []
    def tick(_):  # files keep changing for five rounds, then stop
        ticks.append(1)
        if len(ticks) <= 5:
            f = product / ".worktrees/A/work.txt"
            f.write_text("x")
            os.utime(f, (2e9 + len(ticks), 2e9 + len(ticks)))
    monkeypatch.setattr(factory.time, "sleep", tick)
    monkeypatch.setattr(factory, "STUCK_AFTER", 3)
    assert "STUCK? A" in run("watch", capsys=capsys)
    assert len(ticks) == 8
    work(product, "A")
    run("merge", "A", capsys=capsys)
    assert "nothing is building" in run("watch", capsys=capsys)


def test_question_survives_the_chat_and_keeps_failures(product, tmp_path, capsys):
    add([{"id": "A"}], tmp_path, capsys)
    start(capsys)
    run("fail", "A", "first try", capsys=capsys)
    first = start(capsys)
    assert json.loads(run("running", capsys=capsys)) == first
    run("question", "A", "Euro or lei?", capsys=capsys)
    assert "question: Euro or lei?" in run("status", capsys=capsys)
    assert start(capsys) == []
    run("answer", "A", "lei", capsys=capsys)
    again = start(capsys)[0]
    assert again["answers"] == ["Euro or lei? -> lei"] and again["failures"] == ["first try"]


def run_check_script(tmp_path, test_code):
    s = tmp_path / "copy/server"
    s.mkdir(parents=True)
    (s / "pyproject.toml").write_text("""[project]
name = "x"
version = "0"
requires-python = ">=3.12"
[dependency-groups]
dev = ["pytest", "ruff"]
[tool.pytest.ini_options]
addopts = "-k nothing_matches"
""")
    (s / "test_x.py").write_text(test_code)
    subprocess.run(["uv", "lock", "-q"], cwd=s, check=True)
    return subprocess.run([str(factory.HOME / "check.sh"), str(tmp_path / "copy")], capture_output=True, text=True)


def test_check_refuses_skipped_tests_and_ignores_product_options(tmp_path):
    ok = run_check_script(tmp_path / "a", "def test_a():\n    assert 1 + 1 == 2\n")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    skipped = run_check_script(tmp_path / "b", "import pytest\n\n\n@pytest.mark.skip\ndef test_a():\n    assert False\n\n\ndef test_b():\n    pass\n")
    assert skipped.returncode != 0 and "skipped" in skipped.stdout


def test_conflict_costs_no_try(product, tmp_path, capsys):
    add([{"id": "A", "files": ["server/a"]}, {"id": "B", "files": ["server/b"]}], tmp_path, capsys)
    start(capsys)
    work(product, "A", "APP.md", "one")
    tree = work(product, "B", "APP.md", "two")
    run("merge", "A", capsys=capsys)
    assert "no try lost" in run("merge", "B", capsys=capsys)
    assert start(capsys)[0]["failures"] == []
    subprocess.run(["git", "merge", "-q", "main"], cwd=tree, capture_output=True)
    (tree / "APP.md").write_text("one and two")
    sh("git", "commit", "-qam", "merge main", cwd=tree)
    assert "B merged" in run("merge", "B", capsys=capsys)


def test_new_uses_an_empty_folder_but_not_a_full_one(tmp_path, capsys):
    (tmp_path / "mine").mkdir()
    assert factory.main(["new", str(tmp_path / "mine")]) == 0
    assert (tmp_path / "mine/factory/tasks.json").exists()
    assert factory.main(["new", str(tmp_path / "mine")]) == 1
