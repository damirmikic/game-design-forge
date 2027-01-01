#!/usr/bin/env python3
"""Find dominated options and the optimal mix in a win-rate matrix.

  matchups.py matchups.json

Input: {"options": ["A","B"], "winrate": [[0.5,0.6],[0.4,0.5]]}
winrate[i][j] is how often option i beats option j (0 to 1). Mirrored cells must add to 1.
"""
import argparse, json, sys
from fractions import Fraction


def validate(names, w, tol=0.011):
    n = len(names)
    if n < 2 or len(w) != n or any(len(r) != n for r in w):
        raise ValueError("winrate must be a square matrix with one row per option (2 or more)")
    for i in range(n):
        for j in range(n):
            if not 0 <= w[i][j] <= 1:
                raise ValueError(f"{names[i]} vs {names[j]}: {w[i][j]} is not between 0 and 1")
            if abs(w[i][j] + w[j][i] - 1) > tol:
                raise ValueError(f"{names[i]} vs {names[j]}: the two directions add to {w[i][j] + w[j][i]:.2f}, not 1")


def equilibrium(w):
    """Optimal mix of the symmetric zero-sum game. Exact simplex with Bland's rule."""
    n = len(w)
    # Payoff > 0 keeps the LP bounded: maximise sum(z) with M z <= 1, z >= 0; the mix is z / sum(z).
    d = [[(Fraction(w[i][j]).limit_denominator(10**6) - Fraction(w[j][i]).limit_denominator(10**6)) / 2 + 1 for j in range(n)] for i in range(n)]
    t = [d[i] + [Fraction(int(i == k)) for k in range(n)] + [Fraction(1)] for i in range(n)]
    cost = [Fraction(-1)] * n + [Fraction(0)] * (n + 1)
    basis = list(range(n, 2 * n))
    while True:
        col = next((c for c in range(2 * n) if cost[c] < 0), None)
        if col is None:
            break
        row = min((r for r in range(n) if t[r][col] > 0), key=lambda r: (t[r][-1] / t[r][col], basis[r]))
        piv = t[row][col]
        t[row] = [x / piv for x in t[row]]
        for r in range(n):
            if r != row and t[r][col]:
                k = t[r][col]
                t[r] = [x - k * y for x, y in zip(t[r], t[row])]
        k = cost[col]
        cost = [x - k * y for x, y in zip(cost, t[row])]
        basis[row] = col
    z = [Fraction(0)] * n
    for r, b in enumerate(basis):
        if b < n:
            z[b] = t[r][-1]
    s = sum(z)
    return [float(x / s) for x in z]


def dominated(w):
    """Pairs (a, b): b does at least as well as a against everything, and better somewhere."""
    n = len(w)
    return [(a, b) for a in range(n) for b in range(n) if a != b
            and all(w[b][k] >= w[a][k] for k in range(n)) and any(w[b][k] > w[a][k] for k in range(n))]


def report(names, w):
    n, mix, out = len(names), equilibrium(w), []
    width = max(map(len, names)) + 2
    field = [sum(mix[j] * w[i][j] for j in range(n)) for i in range(n)]
    out.append("If everyone played optimally:\n")
    out.append("option".ljust(width) + "share".rjust(8) + "win rate vs that field".rjust(25) + "  worst matchup")
    for i in sorted(range(n), key=lambda i: -mix[i]):
        worst = min((j for j in range(n) if j != i), key=lambda j: w[i][j])
        out.append(names[i].ljust(width) + f"{mix[i]:.1%}".rjust(8) + f"{field[i]:.1%}".rjust(25) + f"  {names[worst]} ({w[i][worst]:.0%})")
    flags = []
    for a, b in dominated(w):
        flags.append(f"DOMINATED: {names[a]} is never better than {names[b]} in any matchup.")
    for i in range(n):
        if mix[i] > 0.6:
            flags.append(f"DOMINANT: {names[i]} would be {mix[i]:.0%} of an optimal field.")
        elif mix[i] < 1e-9 and field[i] < 0.45:
            flags.append(f"NO PLACE: {names[i]} is unused in an optimal field and wins only {field[i]:.0%} against it.")
        for j in range(n):
            if w[i][j] >= 0.7 and i != j:
                flags.append(f"HARD COUNTER: {names[i]} beats {names[j]} {w[i][j]:.0%} of the time.")
    out += ["", "Flags:"] + ([f"- {f}" for f in flags] or ["- none"])
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file")
    a = p.parse_args(argv)
    try:
        with open(a.file, encoding="utf-8") as f:
            d = json.load(f)
        validate(d["options"], d["winrate"])
    except (OSError, KeyError, ValueError, TypeError) as e:
        sys.exit(f"Error: {e}")
    print(report(d["options"], d["winrate"]))


if __name__ == "__main__":
    main()
