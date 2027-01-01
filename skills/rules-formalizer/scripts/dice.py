#!/usr/bin/env python3
"""Exact dice probabilities (no simulation).

  dice.py "2d6+3" --target 10           chance to roll 10 or more
  dice.py "2d20kh1" --target 15         keep highest 1 (kl = keep lowest)
  dice.py "5d6" --success 5 --target 2  pool: dice showing 5+ count as successes
"""
import argparse, math, re, sys
from fractions import Fraction
from itertools import combinations_with_replacement

TERM = re.compile(r"([+-]?)(?:(\d*)d(\d+)(?:(kh|kl)(\d+))?|(\d+))")


def convolve(a, b, sign=1):
    out = {}
    for x, p in a.items():
        for y, q in b.items():
            out[x + sign * y] = out.get(x + sign * y, 0) + p * q
    return out


def roll(n, sides, keep=None, k=None, success=None):
    if n < 1 or sides < 1:
        raise ValueError("dice count and sides must be at least 1")
    if n > 200 or sides > 1000:
        raise ValueError("limit: 200 dice, 1000 sides")
    if keep is None:
        die = {}
        for f in range(1, sides + 1):
            v = f if success is None else int(f >= success)
            die[v] = die.get(v, 0) + Fraction(1, sides)
        out = {0: Fraction(1)}
        for _ in range(n):
            out = convolve(out, die)
        return out
    if not 1 <= k <= n:
        raise ValueError("cannot keep more dice than are rolled")
    if math.comb(n + sides - 1, n) > 2_000_000:
        raise ValueError("keep-highest/lowest with this many dice is too large")
    out, total = {}, Fraction(1, sides ** n)
    for combo in combinations_with_replacement(range(1, sides + 1), n):  # sorted ascending
        ways = math.factorial(n)
        for f in set(combo):
            ways //= math.factorial(combo.count(f))
        kept = [f if success is None else int(f >= success) for f in (combo[-k:] if keep == "kh" else combo[:k])]
        out[sum(kept)] = out.get(sum(kept), 0) + ways * total
    return out


def distribution(expr, success=None):
    s, pos, out = expr.lower().replace(" ", ""), 0, {0: Fraction(1)}
    if not s:
        raise ValueError("empty expression")
    while pos < len(s):
        m = TERM.match(s, pos)
        if not m or (pos and not m[1]):
            raise ValueError(f"cannot read '{s[pos:]}' in '{expr}'")
        sign = -1 if m[1] == "-" else 1
        part = {int(m[6]): Fraction(1)} if m[6] else roll(int(m[2] or 1), int(m[3]), m[4], int(m[5]) if m[5] else None, success)
        out, pos = convolve(out, part, sign), m.end()
    return dict(sorted(out.items()))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("expr"); p.add_argument("--target", type=int); p.add_argument("--success", type=int)
    a = p.parse_args(argv)
    try:
        d = distribution(a.expr, a.success)
    except ValueError as e:
        sys.exit(f"Error: {e}")
    mean = sum(v * q for v, q in d.items())
    sd = math.sqrt(sum(q * (v - mean) ** 2 for v, q in d.items()))
    print(f"{a.expr}{f' (successes on {a.success}+)' if a.success else ''}: mean {float(mean):.2f}, std dev {sd:.2f}, range {min(d)} to {max(d)}")
    if a.target is not None:
        print(f"Chance of {a.target} or more: {float(sum(q for v, q in d.items() if v >= a.target)):.1%}")
    if len(d) <= 40:
        top = max(d.values())
        for v, q in d.items():
            print(f"{v:5} {float(q):7.2%} {'#' * round(40 * q / top)}")


if __name__ == "__main__":
    main()
