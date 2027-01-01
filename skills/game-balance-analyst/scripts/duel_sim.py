#!/usr/bin/env python3
"""Simulate every 1v1 matchup and report win rates.

  duel_sim.py units.json --trials 20000 --seed 1 --out matchups.json
  duel_sim.py --example        print a sample units.json

Each round both units attack once; the order is random per duel unless `speed` differs
(higher speed always goes first). A duel that hits the round limit counts as half a win each.
"""
import argparse, json, math, random, re, sys

EXAMPLE = {"units": {
    "Warrior": {"hp": 40, "hit": 0.75, "damage": "1d8+3", "armor": 2},
    "Mage": {"hp": 24, "hit": 0.85, "damage": "2d6+2", "pierce": True},
    "Rogue": {"hp": 28, "hit": 0.8, "damage": "1d6+2", "attacks": 2, "speed": 1}}}
KEYS = {"hp", "hit", "damage", "armor", "pierce", "attacks", "speed"}


def parse_damage(s):
    m = re.fullmatch(r"(?:(\d*)d(\d+))?([+-]?\d+)?", str(s).replace(" ", ""))
    if not m or not (m[2] or m[3]):
        raise ValueError(f"cannot read damage '{s}' (use forms like 2d6+3, d8 or 5)")
    return (int(m[1] or 1) if m[2] else 0, int(m[2] or 1), int(m[3] or 0))


def prepare(units):
    if len(units) < 2:
        raise ValueError("need at least two units")
    out = {}
    for name, u in units.items():
        unknown = set(u) - KEYS
        if unknown:
            raise ValueError(f"{name}: unknown field(s) {', '.join(sorted(unknown))}")
        if not u.get("hp", 0) > 0 or not 0 <= u.get("hit", -1) <= 1 or "damage" not in u:
            raise ValueError(f"{name}: needs hp > 0, hit between 0 and 1, and damage")
        out[name] = (u["hp"], u["hit"], parse_damage(u["damage"]), u.get("armor", 0), u.get("pierce", False), u.get("attacks", 1), u.get("speed", 0))
    return out


def strike(rng, atk, dfn):
    _, hit, (n, sides, flat), _, pierce, attacks, _ = atk
    total = 0
    for _ in range(attacks):
        if rng.random() < hit:
            dmg = flat + sum(rng.randint(1, sides) for _ in range(n))
            total += max(0, dmg - (0 if pierce else dfn[3]))
    return total


def duel(rng, a, b, max_rounds):
    hp = [a[0], b[0]]
    first = (0 if a[6] > b[6] else 1) if a[6] != b[6] else rng.randrange(2)
    for _ in range(max_rounds):
        for who in (first, 1 - first):
            hp[1 - who] -= strike(rng, (a, b)[who], (a, b)[1 - who])
            if hp[1 - who] <= 0:
                return 1.0 if who == 0 else 0.0
    return 0.5


def simulate(units, trials=10000, seed=1, max_rounds=100):
    u, rng = prepare(units), random.Random(seed)
    names = list(u)
    win = [[0.5] * len(names) for _ in names]
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            r = sum(duel(rng, u[names[i]], u[names[j]], max_rounds) for _ in range(trials)) / trials
            win[i][j], win[j][i] = r, 1 - r
    return names, win


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?"); p.add_argument("--trials", type=int, default=10000); p.add_argument("--seed", type=int, default=1)
    p.add_argument("--max-rounds", type=int, default=100); p.add_argument("--out"); p.add_argument("--example", action="store_true")
    a = p.parse_args(argv)
    if a.example:
        print(json.dumps(EXAMPLE, indent=2)); return
    if not a.file:
        p.error("give a units.json file, or --example")
    if a.trials < 1:
        p.error("--trials must be at least 1")
    try:
        with open(a.file, encoding="utf-8") as f:
            names, win = simulate(json.load(f)["units"], a.trials, a.seed, a.max_rounds)
    except (OSError, KeyError, ValueError) as e:
        sys.exit(f"Error: {e}")
    w = max(map(len, names)) + 2
    print(f"Row's win rate against column, {a.trials:,} duels each, margin up to +/-{1.96 * math.sqrt(.25 / a.trials):.1%}\n")
    print(" " * w + "".join(n.rjust(w) for n in names) + "average".rjust(10))
    for i, n in enumerate(names):
        avg = sum(win[i][j] for j in range(len(names)) if j != i) / (len(names) - 1)
        print(n.ljust(w) + "".join(("-" if i == j else f"{win[i][j]:.1%}").rjust(w) for j in range(len(names))) + f"{avg:.1%}".rjust(10))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"options": names, "winrate": [[round(x, 4) for x in r] for r in win]}, f, indent=2)
        print(f"\nWrote {a.out}. Next: matchups.py {a.out}")


if __name__ == "__main__":
    main()
