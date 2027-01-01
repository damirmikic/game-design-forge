#!/usr/bin/env python3
"""Design decision log with circular-change warnings. Stores design/decisions.json.

  design_log.py set player_health 120 --why "..." [--source PT-005] [--by Ana]
  design_log.py decide "Cut crafting" --why "..." [--status rejected] [--tags a,b]
  design_log.py check player_health 100     design_log.py history player_health
  design_log.py find crafting               design_log.py render
"""
import argparse, datetime, json, os, pathlib, sys

STATUSES = ["accepted", "rejected", "reverted", "superseded", "open"]


def parse(v):
    try:
        f = float(v)
    except ValueError:
        return v
    if f != f or f in (float("inf"), float("-inf")):
        return v
    return int(f) if f.is_integer() else f


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def load(path):
    if not path.exists():
        return {"decisions": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{path} is not valid JSON ({e}). Fix it by hand; nothing was changed.")


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def history(data, param):
    return [d for d in data["decisions"] if d.get("param") == param]


def warnings(hist, new):
    """Warn when `new` lands on, or near, a value that was tried and left, or keeps reversing."""
    out = []
    if not hist:
        return out
    current = hist[-1]["to"]
    if new == current:
        return [f"Value is already {current}."]
    values = [h["to"] for h in hist]
    span = (max(values) - min(values)) if all(map(num, values)) else 0
    for i, h in enumerate(hist[:-1]):
        old, left = h["to"], hist[i + 1]
        near = num(old) and num(new) and num(current) and span and abs(old - new) <= 0.1 * span and abs(old - new) < abs(current - new)
        if old == new or near:
            word = "was already tried" if old == new else f"is close to {old}, already tried"
            out.append(f"{new} {word} ({h['id']}) and abandoned in {left['id']}: {left['why']}")
    seq = values + [new]
    if all(map(num, seq)):
        steps = [b - a for a, b in zip(seq, seq[1:]) if b != a]
        flips = sum(1 for a, b in zip(steps, steps[1:]) if (a > 0) != (b > 0))
        if flips >= 2:
            out.append(f"This value has changed direction {flips} times ({' -> '.join(map(str, seq))}). "
                       "The real problem is probably in another system.")
    return out


def add(data, **fields):
    n = max([int(d["id"].split("-")[1]) for d in data["decisions"]] or [0]) + 1
    entry = {"id": f"DEC-{n:03}", "date": datetime.date.today().isoformat(), **{k: v for k, v in fields.items() if v not in (None, [], "")}}
    data["decisions"].append(entry)
    return entry


def line(d):
    what = f"{d['param']}: {d.get('from', '(new)')} -> {d['to']}" if "param" in d else f"{d['title']} [{d['status']}]"
    src = f" (source: {d['source']})" if d.get("source") else ""
    return f"{d['id']} {d['date']}  {what} - {d['why']}{src}"


def render(data):
    out = ["# Design decisions", "", "Generated from `decisions.json`. Do not edit by hand.", "", "## Current values", ""]
    cur = {d["param"]: d for d in data["decisions"] if "param" in d}
    cell = lambda v: str(v).replace("|", "\\|").replace("\n", " ")
    if cur:
        out += ["| Parameter | Value | Last changed | Why |", "|---|---|---|---|"]
        out += [f"| {cell(k)} | {cell(d['to'])} | {d['date']} ({d['id']}) | {cell(d['why'])} |" for k, d in sorted(cur.items())]
    else:
        out.append("None yet.")
    out += ["", "## Log", ""] + [f"- {line(d)}" for d in reversed(data["decisions"])]
    return "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", default="design/decisions.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("set", "decide"):
        c = sub.add_parser(name)
        c.add_argument("param" if name == "set" else "title")
        if name == "set":
            c.add_argument("value")
        else:
            c.add_argument("--status", choices=STATUSES, default="accepted")
        c.add_argument("--why", required=True); c.add_argument("--source"); c.add_argument("--by"); c.add_argument("--tags", default="")
    c = sub.add_parser("check"); c.add_argument("param"); c.add_argument("value")
    c = sub.add_parser("history"); c.add_argument("param")
    c = sub.add_parser("find"); c.add_argument("text")
    sub.add_parser("render")
    a = p.parse_args(argv)
    path = pathlib.Path(a.file)
    data = load(path)
    if a.cmd in ("set", "check"):
        new, hist = parse(a.value), history(data, a.param)
        warn = warnings(hist, new)
        for w in warn:
            print("WARNING: " + w)
        if a.cmd == "check":
            if not warn:
                print("No conflict with earlier decisions." if hist else "No history for this parameter.")
            return
        if hist and hist[-1]["to"] == new:
            print("Nothing logged.")
            return
        d = add(data, param=a.param, **({"from": hist[-1]["to"]} if hist else {}), to=new, why=a.why, source=a.source, by=a.by,
                tags=[t.strip() for t in a.tags.split(",") if t.strip()])
        save(path, data)
        print("Logged " + line(d))
    elif a.cmd == "decide":
        d = add(data, title=a.title, status=a.status, why=a.why, source=a.source, by=a.by,
                tags=[t.strip() for t in a.tags.split(",") if t.strip()])
        save(path, data)
        print("Logged " + line(d))
    elif a.cmd in ("history", "find"):
        hits = history(data, a.param) if a.cmd == "history" else [
            d for d in data["decisions"] if a.text.lower() in json.dumps(d, ensure_ascii=False).lower()]
        print("\n".join(map(line, hits)) or "Nothing found.")
    elif a.cmd == "render":
        out = path.parent / "DECISIONS.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(data), encoding="utf-8")
        print(f"Wrote {out}")


if __name__ == "__main__":
    main()
