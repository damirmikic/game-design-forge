#!/usr/bin/env python3
"""The real cost of a random drop, including unlucky players. Exact, not simulated.

  odds.py --rate 0.02                                   no protection
  odds.py --rate 0.02 --pity 80                         guaranteed on try 80
  odds.py --rate 0.006 --pity 90 --soft 74 --step 0.06  rate rises by 0.06 per try from try 74
  odds.py --rate 0.05 --collect 6                       all 6 equally likely items
  Add --price 2.50 to show money instead of tries.
"""
import argparse, math, sys


def first_drop(rate, pity=None, soft=None, step=0.0, limit=1_000_000):
    """P(first drop happens on try k), for k = 1, 2, ..."""
    if not 0 < rate <= 1:
        raise ValueError("rate must be above 0 and at most 1")
    if pity is not None and pity < 1:
        raise ValueError("pity must be at least 1")
    if (soft is None) != (step == 0):
        raise ValueError("--soft and --step go together")
    if step < 0:
        raise ValueError("--step cannot be negative")
    out, alive, k = [], 1.0, 0
    while alive > 1e-9 and k < limit:
        k += 1
        q = rate + (max(0, k - soft + 1) * step if soft else 0)
        q = 1.0 if pity and k >= pity else min(1.0, q)
        out.append(alive * q)
        alive *= 1 - q
    if alive > 1e-6:
        raise ValueError("rate is too small to compute")
    return out


def percentile(pmf, q):
    c = 0.0
    for k, x in enumerate(pmf, 1):
        c += x
        if c >= q - 1e-12:
            return k
    return len(pmf)


def collect(rate, m, limit=200_000):
    """P(set of m equally likely items is complete on try k). rate = chance a try gives any item."""
    if not 0 < rate <= 1 or m < 1:
        raise ValueError("rate must be above 0 and at most 1, and --collect at least 1")
    state, out = [1.0] + [0.0] * m, []
    while 1 - state[m] > 1e-9 and len(out) < limit:
        new = [0.0] * (m + 1)
        for have, x in enumerate(state):
            up = rate * (m - have) / m
            new[have] += x * (1 - up)
            if have < m:
                new[have + 1] += x * up
        out.append(new[m] - state[m])
        state = new
    if 1 - state[m] > 1e-6:
        raise ValueError("rate is too small to compute")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rate", type=float, required=True); p.add_argument("--pity", type=int); p.add_argument("--soft", type=int)
    p.add_argument("--step", type=float, default=0.0); p.add_argument("--collect", type=int); p.add_argument("--price", type=float)
    a = p.parse_args(argv)
    try:
        if a.collect and (a.pity or a.soft):
            raise ValueError("--collect cannot be combined with pity")
        pmf = collect(a.rate, a.collect) if a.collect else first_drop(a.rate, a.pity, a.soft, a.step)
    except ValueError as e:
        sys.exit(f"Error: {e}")
    fmt = (lambda t: f"{t * a.price:,.2f} ({t:,.1f} tries)") if a.price else (lambda t: f"{t:,.1f} tries")
    mean = sum(k * x for k, x in enumerate(pmf, 1))
    print(f"Average:                     {fmt(mean)}")
    print(f"Half of players done by:     {fmt(percentile(pmf, .5))}")
    print(f"Unlucky 1 in 20 needs over:  {fmt(percentile(pmf, .95) - 1)}")
    print(f"Unlucky 1 in 100 needs over: {fmt(percentile(pmf, .99) - 1)}")
    if a.pity:
        print(f"Worst case:                  {fmt(len(pmf))}")
        print(f"Effective rate with pity:    {1 / mean:.2%} (advertised base {a.rate:.2%})")
    else:
        print("Worst case:                  no limit - some players will never finish")


if __name__ == "__main__":
    main()
