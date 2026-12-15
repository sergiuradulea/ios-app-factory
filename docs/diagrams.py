#!/usr/bin/env python3
"""Draws the README diagrams into docs/ as SVG: python3 docs/diagrams.py
Style from the architecture-diagram skill (Cocoon AI, MIT), without purple."""
import html
import pathlib

OUT = pathlib.Path(__file__).resolve().parent
IOS = (OUT.parent / "sim.sh").exists()
FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
KIND = {"me": ("rgba(120,53,15,0.35)", "#fbbf24"), "agent": ("rgba(6,78,59,0.4)", "#34d399"),
        "check": ("rgba(8,51,68,0.45)", "#22d3ee"), "stop": ("rgba(136,19,55,0.4)", "#fb7185"),
        "plain": ("rgba(30,41,59,0.5)", "#94a3b8")}
LEGEND = [("me", "me"), ("agent", "agents"), ("check", "checks"), ("stop", "failed / stopped"), ("plain", "other")]
GREY, RED = "#64748b", "#fb7185"
T, S, L = 13, 10.5, 10  # font sizes: titles, sublabels, arrow labels


def e(s):
    return html.escape(s, quote=True)


class Diagram:
    def __init__(self, w, h, title, sub):
        self.w, self.h, self.arrows, self.shapes = w, h, [], []
        self.shapes.append(f'<circle cx="34" cy="31" r="5" fill="#22d3ee"/>'
                           f'<text x="50" y="36" fill="#f8fafc" font-size="16" font-weight="700">{e(title)}</text>'
                           f'<text x="{58 + len(title) * 9.8:.0f}" y="36" fill="#64748b" font-size="{S}">{e(sub)}</text>')

    def fits(self, lines, width, size):
        for line in lines:
            if len(line) * size * 0.6 > width - 14:
                print(f"too wide for {width}px: {line!r}")

    def text(self, cx, top, lines, title_color="#f8fafc"):
        out = []
        for i, line in enumerate(lines):
            size, color, weight = (T, title_color, 600) if i == 0 else (S, "#94a3b8", 400)
            out.append(f'<text x="{cx}" y="{top + i * 17}" fill="{color}" font-size="{size}" '
                       f'font-weight="{weight}" text-anchor="middle">{e(line)}</text>')
        return "".join(out)

    def box(self, x, y, w, h, kind, *lines, pill=False):
        fill, stroke = KIND[kind]
        self.fits(lines, w, S)
        r = h / 2 if pill else 6
        top = y + h / 2 - (len(lines) - 1) * 17 / 2 + 4
        self.shapes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#0f172a"/>'
                           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
                           + self.text(x + w / 2, top, lines))

    def diamond(self, cx, cy, w, h, kind, *lines):
        fill, stroke = KIND[kind]
        self.fits(lines, w * 0.7, T)
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        top = cy - (len(lines) - 1) * 16 / 2 + 4
        rows = "".join(f'<text x="{cx}" y="{top + i * 16}" fill="#f8fafc" font-size="{S + 1}" font-weight="600" '
                       f'text-anchor="middle">{e(line)}</text>' for i, line in enumerate(lines))
        self.shapes.append(f'<polygon points="{pts}" fill="#0f172a"/><polygon points="{pts}" fill="{fill}" '
                           f'stroke="{stroke}" stroke-width="1.5"/>' + rows)

    def region(self, x, y, w, h, kind, label):
        stroke = KIND[kind][1]
        self.arrows.insert(0, f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" stroke="{stroke}" '
                              f'stroke-opacity="0.55" stroke-width="1" stroke-dasharray="8,4"/>'
                              f'<text x="{x + 14}" y="{y + 20}" fill="{stroke}" font-size="{L}" font-weight="600" '
                              f'letter-spacing="1.5">{e(label.upper())}</text>')

    def arrow(self, points, label=None, at=None, fail=False):
        color = RED if fail else GREY
        d = "M " + " L ".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="5,4"' if fail else ""
        self.arrows.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.4"{dash} '
                           f'marker-end="url(#{"red" if fail else "grey"})"/>')
        if label:
            x, y = at or points[len(points) // 2]
            for i, line in enumerate(label.split("\n")):
                w = len(line) * L * 0.6 + 10
                yy = y + i * 14
                self.shapes.append(f'<rect x="{x - w / 2:.0f}" y="{yy - 10}" width="{w:.0f}" height="14" rx="3" fill="#020617"/>'
                                   f'<text x="{x}" y="{yy + 1}" fill="{"#fda4af" if fail else "#cbd5e1"}" font-size="{L}" '
                                   f'text-anchor="middle">{e(line)}</text>')

    def dot(self, x, y, end=False):
        ring = f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="#94a3b8" stroke-width="1.5"/>' if end else ""
        self.shapes.append(ring + f'<circle cx="{x}" cy="{y}" r="5" fill="#94a3b8"/>')

    def svg(self):
        h = self.h + 44
        x, legend = 24, []
        for kind, name in LEGEND:
            fill, stroke = KIND[kind]
            legend.append(f'<rect x="{x}" y="{h - 30}" width="14" height="10" rx="2" fill="{fill}" stroke="{stroke}"/>'
                          f'<text x="{x + 20}" y="{h - 21}" fill="#94a3b8" font-size="{L}">{e(name)}</text>')
            x += 20 + len(name) * 6 + 28
        marker = lambda id, c: (f'<marker id="{id}" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">'
                                f'<polygon points="0 0, 10 3.5, 0 7" fill="{c}"/></marker>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {h}" width="{self.w}" font-family="{e(FONT)}">'
                f'<defs>{marker("grey", GREY)}{marker("red", RED)}'
                '<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
                '<path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1e293b" stroke-width="0.5"/></pattern></defs>'
                f'<rect width="{self.w}" height="{h}" rx="10" fill="#020617"/>'
                f'<rect width="{self.w}" height="{h}" rx="10" fill="url(#grid)"/>'
                + "".join(self.arrows) + "".join(self.shapes) + "".join(legend) + "</svg>\n")


def how_it_works():
    w = 1020 if IOS else 1000
    d = Diagram(w, 610, "How it works", "four stages with me, then agents")
    d.region(20, 60, w - 40, 150, "me", "With me")
    if IOS:
        steps = [("1 · Research", "App Store: who charts,", "prices, complaints"),
                 ("2 · Plan", "grilling → spec", "flows, screens, server?"),
                 ("3 · Design", "three looks, I pick", "prototype on my iPhone"),
                 ("4 · Tasks", "small tasks, each with", "checks for 'done'"),
                 ("5 · Allow", "the simulator tool", "once, before I leave")]
        bw, xs = 172, [40, 232, 424, 616, 808]
    else:
        steps = [("1 · Research", "competitors, prices,", "complaints → go/no-go"),
                 ("2 · Plan", "grilling → spec", "architecture, flows, screens"),
                 ("3 · Design", "three directions, I pick", "clickable prototype"),
                 ("4 · Tasks", "small tasks, each with", "checks for 'done'")]
        bw, xs = 200, [40, 280, 520, 760]
    for x, lines in zip(xs, steps):
        d.box(x, 100, bw, 86, "me", *lines)
    for a, b in zip(xs, xs[1:]):
        d.arrow([(a + bw, 143), (b, 143)])
    lx = xs[-1]
    d.region(20, 250, w - 40, 150, "agent", "Agents, in the background")
    loop = ("Build loop", "own worktree + simulator", "build·review·fix·merge") if IOS else \
        ("Build loop", "build · review · fix · merge", "parallel when files differ")
    d.box(lx, 290, bw, 86, "agent", *loop)
    d.box(360, 290, 240, 86, "check", "Milestone review", "the whole milestone", "against the spec")
    d.arrow([(lx + bw / 2, 186), (lx + bw / 2, 290)])
    d.arrow([(lx, 318), (600, 318)])
    d.arrow([(600, 350), (lx, 350)], "problems → tasks", at=((600 + lx) / 2, 366))
    d.region(20, 440, w - 40, 150, "me", "With me")
    d.box(360, 480, 240, 86, "me", "I try the app", "on my iPhone" if IOS else "in the browser", "my notes → tasks")
    d.box(40, 480, 240, 86, "me", "Learn", "up to 3 factory fixes", "each needs my yes")
    d.arrow([(480, 376), (480, 480)])
    d.arrow([(360, 523), (280, 523)])
    if IOS:
        d.box(lx, 480, bw, 86, "me", "TestFlight", "only after my yes", "internal testers")
        d.arrow([(600, 523), (lx, 523)], "my yes", at=((600 + lx) / 2, 513))
    return d


def task():
    d = Diagram(1160, 580, "One task", "workflows/task.js, one try")
    d.box(30, 200, 180, 100, "agent", "Builder", "own worktree", "new tests fail first", "checks the prototype")
    d.region(240, 120, 220, 260, "check", "Review, in parallel")
    d.box(260, 160, 180, 74, "check", "Code + security", "reviewer")
    ui = ("UI reviewer", "taps through it in", "its own simulator,", "largest text too") if IOS else \
        ("UI reviewer", "uses the app like", "a person, against", "the prototype")
    d.box(260, 260, 180, 100, "check", *ui)
    d.arrow([(210, 250), (240, 250)])
    d.diamond(570, 250, 190, 120, "check", "Problems", "proven with", "evidence?")
    d.arrow([(460, 250), (475, 250)])
    d.diamond(810, 250, 190, 120, "check", "Anything", "nobody could", "try?")
    d.arrow([(665, 250), (715, 250)], "no", at=(690, 244))
    d.box(970, 130, 170, 60, "agent", "pass", "→ merge check", pill=True)
    d.box(970, 310, 170, 60, "me", "question", "waits for me", pill=True)
    d.arrow([(905, 250), (930, 250), (930, 160), (970, 160)], "no", at=(930, 205))
    d.arrow([(905, 250), (930, 250), (930, 340), (970, 340)], "yes", at=(930, 300))
    d.box(485, 430, 170, 80, "agent", "Fixer", "only the findings:", "fix or dispute each")
    d.arrow([(570, 310), (570, 430)], "yes", at=(570, 374))
    d.box(725, 430, 170, 80, "check", "Re-check", "only those findings", "and the fix")
    d.arrow([(655, 470), (725, 470)])
    d.arrow([(810, 430), (810, 310)], "fixed", at=(810, 374))
    d.box(970, 440, 170, 60, "stop", "fail", "one try used", pill=True)
    d.arrow([(895, 470), (970, 470)], "2 rounds", at=(932, 462), fail=True)
    d.arrow([(810, 510), (810, 550), (570, 550), (570, 510)], "still failing · max 2 rounds", at=(690, 554), fail=True)
    return d


def states():
    d = Diagram(1100, 430, "The life of a task", "only factory.py writes factory/tasks.json")
    d.dot(40, 242)
    d.box(90, 210, 170, 64, "plain", "todo", "in the queue")
    d.box(440, 210, 170, 64, "agent", "building", "own worktree")
    d.box(860, 210, 170, 64, "check", "merged", "passed every check")
    d.box(650, 80, 170, 64, "me", "waiting", "a question for me")
    d.box(650, 350, 170, 64, "stop", "parked", "3 failed tries")
    d.dot(1068, 242, end=True)
    d.arrow([(49, 242), (90, 242)])
    d.arrow([(260, 226), (440, 226)], "next", at=(350, 220))
    d.arrow([(440, 258), (260, 258)], "failed: stronger model\nclash: no try lost", at=(350, 282), fail=True)
    d.arrow([(610, 242), (860, 242)], "merge passes the check", at=(735, 236))
    d.arrow([(560, 210), (560, 112), (650, 112)], "question", at=(560, 165))
    d.arrow([(560, 274), (560, 382), (650, 382)], "3rd failed try", at=(560, 330), fail=True)
    d.arrow([(820, 112), (945, 112), (945, 210)], "checked by hand", at=(945, 165))
    d.arrow([(650, 96), (175, 96), (175, 210)], "answer", at=(400, 96))
    d.arrow([(650, 398), (175, 398), (175, 274)], "answer", at=(400, 398))
    d.arrow([(1030, 242), (1059, 242)])
    return d


def merge_check():
    d = Diagram(1120, 400, "The merge check", "nothing reaches main without it")
    d.box(30, 110, 150, 70, "plain", "Task branch", "its last commit")
    d.box(220, 90, 200, 110, "check", "Guards", "nothing uncommitted", "no factory files", "no deleted tests")
    d.box(460, 110, 180, 70, "check", "Clean copy", "main + the task")
    if IOS:
        d.box(680, 70, 200, 160, "check", "check.sh", "eslint · tsc · jest", "expo export", "native build",
              "server: ruff·pytest", "no skipped tests")
        bottom = 230
    else:
        d.box(680, 80, 200, 130, "check", "check.sh", "server: ruff · pytest", "web: eslint · tsc", "vitest · build",
              "no skipped tests")
        bottom = 210
    d.box(920, 102, 180, 86, "agent", "Merge", "the commit tested", "+ GitHub backup")
    d.box(440, 310, 200, 64, "stop", "Failed try", "next: stronger model")
    d.box(700, 310, 220, 64, "plain", "Back to the queue", "no try lost")
    d.arrow([(180, 145), (220, 145)])
    d.arrow([(420, 145), (460, 145)], "ok", at=(440, 137))
    d.arrow([(640, 145), (680, 145)])
    d.arrow([(880, 145), (920, 145)], "pass", at=(900, 137))
    d.arrow([(320, 200), (320, 342), (440, 342)], "not ok", at=(320, 280), fail=True)
    d.arrow([(740, bottom), (740, bottom + 30), (540, bottom + 30), (540, 310)], "fail", at=(640, bottom + 30), fail=True)
    d.arrow([(840, bottom), (840, 310)], "conflict", at=(840, (bottom + 310) / 2))
    return d


def simulators():
    d = Diagram(1120, 300, "Simulators without windows", "sim.sh, one phone per task")
    d.box(30, 120, 150, 64, "plain", "Worktree", "one per task")
    d.diamond(310, 152, 180, 110, "check", "Native code", "seen before?")
    d.box(480, 80, 200, 70, "agent", "Cached build", "starts in ~25 s")
    d.box(480, 200, 200, 70, "agent", "Native build", "~2 min, one at a time")
    d.box(720, 110, 170, 86, "agent", "Own simulator", "no window", "own Metro port")
    d.box(930, 110, 170, 86, "check", "Agents use it", "any state by link", "screenshots, taps")
    d.arrow([(180, 152), (220, 152)])
    d.arrow([(400, 152), (440, 152), (440, 115), (480, 115)], "yes", at=(440, 128))
    d.arrow([(440, 152), (440, 235), (480, 235)], "no", at=(440, 200))
    d.arrow([(580, 200), (580, 150)], "cached", at=(580, 178))
    d.arrow([(680, 115), (700, 115), (700, 153), (720, 153)])
    d.arrow([(890, 153), (930, 153)])
    return d


def testflight():
    d = Diagram(1120, 300, "TestFlight", "nothing goes up without my yes")
    d.box(30, 110, 190, 74, "me", "All merged", "and I've tried it")
    d.diamond(330, 147, 150, 100, "me", "My yes?")
    d.box(245, 225, 170, 56, "stop", "Nothing goes up")
    d.box(460, 104, 190, 86, "me", "App record", "I create it in", "App Store Connect")
    d.box(690, 104, 190, 86, "check", "Review check", "purpose texts,", "privacy manifest")
    d.box(920, 104, 180, 86, "agent", "upload.sh", "internal testers", "only")
    d.arrow([(220, 147), (255, 147)])
    d.arrow([(330, 197), (330, 225)], "no", at=(350, 213))
    d.arrow([(405, 147), (460, 147)], "yes", at=(432, 141))
    d.arrow([(650, 147), (690, 147)])
    d.arrow([(880, 147), (920, 147)])
    return d


diagrams = {"how-it-works": how_it_works, "task": task, "task-states": states, "merge-check": merge_check}
if IOS:
    diagrams |= {"simulators": simulators, "testflight": testflight}
for name, draw in diagrams.items():
    (OUT / f"{name}.svg").write_text(draw().svg())
    print(f"docs/{name}.svg")
