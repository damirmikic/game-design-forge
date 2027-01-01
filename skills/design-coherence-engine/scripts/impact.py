#!/usr/bin/env python3
"""Query the skill map: what does a change affect, and which skills does a project need?

  impact.py change core-loop-designer --severity structural
  impact.py kit                      # list project kits
  impact.py kit jam-48h
  impact.py status [--root .]        # which design files exist, which look out of date
"""
import argparse, json, pathlib, sys
from collections import deque

MAP = pathlib.Path(__file__).resolve().parent.parent / "references" / "suite.json"


def load():
    return json.loads(MAP.read_text(encoding="utf-8"))


def downstream(suite, start, max_depth=None):
    """Breadth-first walk. Returns [(skill, distance, via, why)], nearest first, then by tier."""
    skills, out = suite["skills"], {}
    for e in suite["edges"]:
        out.setdefault(e["from"], []).append(e)
    seen, queue, found = {start}, deque([(start, 0)]), []
    while queue:
        node, dist = queue.popleft()
        if max_depth is not None and dist >= max_depth:
            continue
        for e in sorted(out.get(node, []), key=lambda e: skills[e["to"]]["tier"]):
            if e["to"] not in seen:
                seen.add(e["to"])
                found.append((e["to"], dist + 1, node, e["why"]))
                queue.append((e["to"], dist + 1))
    return sorted(found, key=lambda f: (f[1], skills[f[0]]["tier"]))


def cmd_change(a):
    suite = load()
    skills = suite["skills"]
    if a.skill not in skills:
        sys.exit(f"Unknown skill '{a.skill}'. Known: {', '.join(skills)}")
    depth = {"cosmetic": 1, "structural": 1, "foundational": None}[a.severity]
    action = {"cosmetic": "update wording", "structural": "re-evaluate", "foundational": "re-evaluate"}[a.severity]
    rows = downstream(suite, a.skill, depth)
    if a.root:
        root = pathlib.Path(a.root)
        skipped = [r for r in rows if not (root / skills[r[0]]["artifact"]).exists()]
        rows = [r for r in rows if r not in skipped]
    print(f"Change in {a.skill} ({a.severity}): {action} {len(rows)} area(s)\n")
    for name, dist, via, why in rows:
        back = "  [UPSTREAM: does it still hold?]" if skills[name]["tier"] < skills[a.skill]["tier"] else ""
        hop = "" if dist == 1 else f" (via {via})"
        print(f"{dist}. {name}{hop} - {why}{back}")
    print("\nThen record the change with design-iteration-tracker.")
    if a.root and skipped:
        print("\nNot started in this project, nothing to update: " + ", ".join(r[0] for r in skipped))


def cmd_kit(a):
    suite = load()
    if not a.name:
        for k, v in suite["kits"].items():
            print(f"{k:22} {v['title']} ({len(v['skills'])} skills)")
        return
    if a.name not in suite["kits"]:
        sys.exit(f"Unknown kit '{a.name}'. Known: {', '.join(suite['kits'])}")
    kit = suite["kits"][a.name]
    print(f"{kit['title']}: suggested order\n")
    for i, s in enumerate(kit["skills"], 1):
        print(f"{i:2}. {s} -> {suite['skills'][s]['artifact']}")


def stale(suite, root):
    """A file is possibly stale when a lower-tier source it depends on is newer."""
    skills, res = suite["skills"], {}
    for e in suite["edges"]:
        if skills[e["from"]]["tier"] >= skills[e["to"]]["tier"]:
            continue
        src, dst = root / skills[e["from"]]["artifact"], root / skills[e["to"]]["artifact"]
        if src.exists() and dst.exists() and src.stat().st_mtime > dst.stat().st_mtime + 1:
            res.setdefault(e["to"], []).append(e["from"])
    return res


def cmd_status(a):
    suite, root = load(), pathlib.Path(a.root)
    old = stale(suite, root)
    have = [s for s, v in suite["skills"].items() if (root / v["artifact"]).exists()]
    if not have:
        print("No design files found. This project has not started, or --root is wrong.")
        return
    for s in have:
        note = f"CHECK: older than {', '.join(old[s])}" if s in old else "ok"
        print(f"{suite['skills'][s]['artifact']:28} {note}")
    print("\nFile times are a hint, not proof: a fresh git clone resets them.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("change"); c.add_argument("skill")
    c.add_argument("--severity", choices=["cosmetic", "structural", "foundational"], default="structural")
    c.add_argument("--root", help="project folder: hide areas that have no design file yet")
    c.set_defaults(f=cmd_change)
    c = sub.add_parser("kit"); c.add_argument("name", nargs="?"); c.set_defaults(f=cmd_kit)
    c = sub.add_parser("status"); c.add_argument("--root", default="."); c.set_defaults(f=cmd_status)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
