#!/usr/bin/env python3
"""How much can this playtest sample tell you?

  samples.py ci --hits 7 --n 10              plausible range for the true rate
  samples.py compare --a 30/50 --b 22/50     is the difference real?
  samples.py plan --base 0.50 --lift 0.05    testers needed per group
  samples.py find --rate 0.33 --n 5          chance to see a problem at least once
"""
import argparse, math, sys
from statistics import NormalDist

Z95 = NormalDist().inv_cdf(0.975)


def wilson(hits, n, z=Z95):
    if n < 1 or not 0 <= hits <= n:
        raise ValueError("need 0 <= hits <= n and n >= 1")
    p, zz = hits / n, z * z
    mid = (p + zz / (2 * n)) / (1 + zz / n)
    half = z * math.sqrt(p * (1 - p) / n + zz / (4 * n * n)) / (1 + zz / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def diff_interval(h1, n1, h2, n2):
    """Newcombe interval for rate B minus rate A. Behaves with small samples."""
    p1, p2 = h1 / n1, h2 / n2
    l1, u1 = wilson(h1, n1)
    l2, u2 = wilson(h2, n2)
    d = p2 - p1
    return d - math.hypot(p2 - l2, u1 - p1), d + math.hypot(u2 - p2, p1 - l1)


def per_group(base, lift, power=0.8):
    a, b = base, base + lift
    if not (0 < a < 1 and 0 < b < 1) or lift == 0:
        raise ValueError("base and base+lift must be between 0 and 1, and lift cannot be 0")
    zb = NormalDist().inv_cdf(power)
    m = (a + b) / 2
    return math.ceil((Z95 * math.sqrt(2 * m * (1 - m)) + zb * math.sqrt(a * (1 - a) + b * (1 - b))) ** 2 / lift ** 2)


def frac(s):
    h, n = map(int, s.split("/"))
    wilson(h, n)
    return h, n


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("ci"); c.add_argument("--hits", type=int, required=True); c.add_argument("--n", type=int, required=True)
    c = sub.add_parser("compare"); c.add_argument("--a", required=True); c.add_argument("--b", required=True)
    c = sub.add_parser("plan"); c.add_argument("--base", type=float, required=True); c.add_argument("--lift", type=float, required=True)
    c.add_argument("--power", type=float, default=0.8)
    c = sub.add_parser("find"); c.add_argument("--rate", type=float, required=True); c.add_argument("--n", type=int, required=True)
    a = p.parse_args(argv)
    try:
        if a.cmd == "ci":
            lo, hi = wilson(a.hits, a.n)
            print(f"Observed {a.hits / a.n:.0%}. With {a.n} testers the true rate is plausibly {lo:.0%} to {hi:.0%} (95%).")
        elif a.cmd == "compare":
            (h1, n1), (h2, n2) = frac(a.a), frac(a.b)
            lo, hi = diff_interval(h1, n1, h2, n2)
            print(f"A {h1 / n1:.0%}, B {h2 / n2:.0%}. B minus A is plausibly {lo * 100:+.0f} to {hi * 100:+.0f} points (95%).")
            print("The difference is unlikely to be chance." if lo > 0 or hi < 0 else "Not proven: this could be chance. Do not call a winner.")
        elif a.cmd == "plan":
            n = per_group(a.base, a.lift, a.power)
            print(f"About {n} testers per group ({2 * n} in total) to detect {a.base:.0%} -> {a.base + a.lift:.0%} with {a.power:.0%} power.")
        else:
            if not 0 <= a.rate <= 1 or a.n < 1:
                raise ValueError("rate must be 0-1 and n at least 1")
            print(f"{1 - (1 - a.rate) ** a.n:.0%} chance that at least one of {a.n} testers hits a problem affecting {a.rate:.0%} of players.")
    except ValueError as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
