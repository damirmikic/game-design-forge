#!/usr/bin/env python3
"""Project one currency over many sessions: balance, time to afford each item, warnings.

  economy_sim.py economy.json [--sessions 50] [--every 5]
  economy_sim.py --example

The simulated player buys `items` in listed order as soon as each is affordable, and keeps
`reserve` unspent. `growth` is the change per session (0.05 = +5%, compounding).
"""
import argparse, json, sys

EXAMPLE = {"start": 50, "cap": None, "reserve": 0,
           "sources": [{"name": "missions", "amount": 100, "growth": 0.02}, {"name": "daily bonus", "amount": 20, "from": 2, "to": 30}],
           "upkeep": [{"name": "repairs", "amount": 25, "growth": 0.01}],
           "items": [{"name": "sword", "cost": 150}, {"name": "armor", "cost": 400}, {"name": "mount", "cost": 1500}]}


def flow(entries, s):
    total = 0.0
    for e in entries:
        first = e.get("from", 1)
        if first <= s <= e.get("to", float("inf")):
            total += e["amount"] * (1 + e.get("growth", 0)) ** (s - first)
    return total


def simulate(cfg, sessions=50):
    for group, key in (("sources", "amount"), ("upkeep", "amount"), ("items", "cost")):
        for e in cfg.get(group, []):
            if not isinstance(e.get(key), (int, float)) or e[key] < 0:
                raise ValueError(f"{group} entry {e.get('name', '?')} needs a non-negative {key}")
    bal, cap = float(cfg.get("start", 0)), cfg.get("cap")
    queue, bought, rows = list(cfg.get("items", [])), [], []
    for s in range(1, sessions + 1):
        income, up = flow(cfg.get("sources", []), s), flow(cfg.get("upkeep", []), s)
        bal += income
        wasted = max(0.0, bal - cap) if cap is not None else 0.0
        bal -= wasted
        unpaid = max(0.0, up - bal)
        bal = max(0.0, bal - up)
        got = []
        while queue and bal - queue[0]["cost"] >= cfg.get("reserve", 0):
            it = queue.pop(0)
            bal -= it["cost"]
            bought.append((it["name"], s))
            got.append(it["name"])
        rows.append(dict(session=s, income=income, upkeep=up, balance=bal, wasted=wasted, unpaid=unpaid, bought=got))
    return rows, bought, queue


def warnings(cfg, rows, bought, left, max_gap):
    out, prev = [], 0
    for name, s in bought:
        if s - prev > max_gap:
            out.append(f"GRIND: {s - prev} sessions of saving before '{name}' (limit {max_gap}).")
        prev = s
    last = rows[-1]
    if left:
        net = last["income"] - last["upkeep"]
        cost = left[0]["cost"] + cfg.get("reserve", 0)
        if cfg.get("cap") is not None and cost > cfg["cap"]:
            out.append(f"IMPOSSIBLE: '{left[0]['name']}' needs {cost:g} but the cap is {cfg['cap']:g}.")
        elif net <= 0:
            out.append(f"STARVED: income does not cover upkeep at session {last['session']}, so '{left[0]['name']}' is out of reach.")
        else:
            out.append(f"UNFINISHED: '{left[0]['name']}' not affordable by session {last['session']} (about {max(0, cost - last['balance']) / net:.0f} more).")
    elif last["income"] > last["upkeep"] and len(rows) - prev > max_gap:
        out.append(f"INFLATION: nothing left to buy after session {prev}; {last['balance']:,.0f} unspent by session {last['session']}.")
    short = [r["session"] for r in rows if r["unpaid"] > 0]
    if short:
        out.append(f"DEBT: upkeep cannot be paid in {len(short)} session(s), first at session {short[0]}.")
    waste = sum(r["wasted"] for r in rows)
    if waste:
        out.append(f"CAP WASTE: {waste:,.0f} currency lost to the cap.")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?"); p.add_argument("--sessions", type=int, default=50); p.add_argument("--every", type=int, default=5)
    p.add_argument("--max-gap", type=int, default=8, help="sessions of saving before it counts as a grind")
    p.add_argument("--example", action="store_true")
    a = p.parse_args(argv)
    if a.example:
        print(json.dumps(EXAMPLE, indent=2)); return
    if not a.file:
        p.error("give an economy.json file, or --example")
    if min(a.sessions, a.every) < 1:
        p.error("--sessions and --every must be at least 1")
    try:
        with open(a.file, encoding="utf-8") as f:
            cfg = json.load(f)
        rows, bought, left = simulate(cfg, a.sessions)
    except (OSError, ValueError, KeyError, AttributeError) as e:
        sys.exit(f"Error: {e}")
    print(f"{'session':>7} {'income':>9} {'upkeep':>9} {'balance':>10}  bought")
    for r in rows:
        if r["bought"] or r["session"] == 1 or r["session"] % a.every == 0:
            print(f"{r['session']:>7} {r['income']:>9,.0f} {r['upkeep']:>9,.0f} {r['balance']:>10,.0f}  {', '.join(r['bought'])}")
    print("\nWarnings:")
    print("\n".join("- " + w for w in warnings(cfg, rows, bought, left, a.max_gap)) or "- none")


if __name__ == "__main__":
    main()
