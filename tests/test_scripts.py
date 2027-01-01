import contextlib, io, itertools, json, math, os, pathlib, random, sys, tempfile, time, unittest
from fractions import Fraction
ROOT = pathlib.Path(__file__).resolve().parent.parent
for d in (ROOT / "skills").glob("*/scripts"):
    sys.path.insert(0, str(d))
sys.path.insert(0, str(ROOT / "tools"))
import design_log, dice, duel_sim, economy_sim, impact, matchups, odds, samples


def run(mod, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.main(list(map(str, args)))
    return buf.getvalue()


class Dice(unittest.TestCase):
    def test_known(self):
        d = dice.distribution("2d6")
        self.assertEqual(d[7], Fraction(6, 36))
        self.assertEqual(sum(v * p for v, p in dice.distribution("2d6+3").items()), 10)
        self.assertEqual(sum(p for v, p in dice.distribution("2d20kh1").items() if v >= 15), Fraction(51, 100))

    def test_keep_matches_brute_force(self):
        for expr, fn in (("4d6kh3", lambda r: sum(sorted(r)[1:])), ("3d6kl2", lambda r: sum(sorted(r)[:2]))):
            n = int(expr[0]); got = dice.distribution(expr); want = {}
            for r in itertools.product(range(1, 7), repeat=n):
                want[fn(r)] = want.get(fn(r), 0) + Fraction(1, 6 ** n)
            self.assertEqual(got, dict(sorted(want.items())))

    def test_pool_and_subtraction(self):
        self.assertEqual(sum(p for v, p in dice.distribution("5d6", 5).items() if v >= 2), 1 - Fraction(2, 3) ** 5 - 5 * Fraction(1, 3) * Fraction(2, 3) ** 4)
        self.assertEqual(min(dice.distribution("d6-d4")), -3)

    def test_rejects_garbage(self):
        for bad in ("", "abc", "2d6x", "2d0", "2d6kh3", "2d6 3d"):
            with self.assertRaises(ValueError, msg=bad):
                dice.distribution(bad)


class Samples(unittest.TestCase):
    def test_wilson(self):
        lo, hi = samples.wilson(7, 10)
        self.assertAlmostEqual(lo, 0.3968, 3); self.assertAlmostEqual(hi, 0.8922, 3)
        self.assertAlmostEqual(samples.wilson(0, 5)[0], 0)

    def test_plan_and_compare(self):
        self.assertTrue(1560 <= samples.per_group(.5, .05) <= 1570)
        self.assertIn("Not proven", run(samples, "compare", "--a", "30/50", "--b", "22/50"))
        self.assertIn("unlikely", run(samples, "compare", "--a", "300/500", "--b", "220/500"))


class Odds(unittest.TestCase):
    def test_geometric(self):
        pmf = odds.first_drop(0.02)
        self.assertAlmostEqual(sum(k * x for k, x in enumerate(pmf, 1)), 50, 3)
        self.assertEqual(odds.percentile(pmf, .95), 149)

    def test_pity(self):
        pmf = odds.first_drop(0.02, 80)
        self.assertEqual(len(pmf), 80); self.assertAlmostEqual(sum(pmf), 1)
        self.assertAlmostEqual(sum(k * x for k, x in enumerate(pmf, 1)), (1 - .98 ** 80) / .02, 6)

    def test_coupon_collector(self):
        pmf = odds.collect(1, 6)
        self.assertAlmostEqual(sum(k * x for k, x in enumerate(pmf, 1)), 6 * sum(1 / i for i in range(1, 7)), 4)


class Balance(unittest.TestCase):
    def test_rps(self):
        for x in matchups.equilibrium([[.5, .7, .3], [.3, .5, .7], [.7, .3, .5]]):
            self.assertAlmostEqual(x, 1 / 3)

    def test_dominated(self):
        w = [[.5, .6, .7], [.4, .5, .6], [.3, .4, .5]]
        self.assertEqual(matchups.equilibrium(w), [1, 0, 0])
        self.assertIn((2, 0), matchups.dominated(w))

    def test_equilibrium_is_unbeatable(self):
        rng = random.Random(4)
        for _ in range(150):
            n = rng.randint(2, 8); w = [[.5] * n for _ in range(n)]
            for i in range(n):
                for j in range(i):
                    w[i][j] = round(rng.random(), 2); w[j][i] = round(1 - w[i][j], 2)
            mix = matchups.equilibrium(w)
            self.assertAlmostEqual(sum(mix), 1)
            for i in range(n):
                self.assertLessEqual(sum(mix[j] * w[i][j] for j in range(n)), .5 + 1e-6)

    def test_validate(self):
        with self.assertRaises(ValueError):
            matchups.validate(["a", "b"], [[.5, .6], [.6, .5]])

    def test_duel_mirror_speed_and_analytic(self):
        u = {"hp": 20, "hit": .7, "damage": "1d6+1"}
        _, w = duel_sim.simulate({"a": u, "b": dict(u)}, 20000)
        self.assertAlmostEqual(w[0][1], .5, delta=.015)
        one = {"hp": 1, "hit": .5, "damage": 1}   # first striker wins 2/3
        _, w = duel_sim.simulate({"a": {**one, "speed": 1}, "b": one}, 40000)
        self.assertAlmostEqual(w[0][1], 2 / 3, delta=.01)

    def test_duel_stalemate_and_bad_input(self):
        _, w = duel_sim.simulate({"a": {"hp": 5, "hit": 0, "damage": 1}, "b": {"hp": 5, "hit": 0, "damage": 1}}, 10)
        self.assertEqual(w[0][1], .5)
        for bad in ({"hp": 5, "hit": 75, "damage": 1}, {"hp": 5, "hit": .5, "damage": "x"}, {"hp": 5, "hit": .5, "damage": 1, "armour": 2}):
            with self.assertRaises(ValueError):
                duel_sim.simulate({"a": bad, "b": bad}, 1)


class Economy(unittest.TestCase):
    def test_arithmetic(self):
        rows, bought, left = economy_sim.simulate({"start": 0, "sources": [{"name": "s", "amount": 10}], "upkeep": [{"name": "u", "amount": 2}], "items": [{"name": "x", "cost": 24}]}, 5)
        self.assertEqual(bought, [("x", 3)]); self.assertEqual(rows[-1]["balance"], 16); self.assertEqual(left, [])

    def test_warnings(self):
        def w(cfg, n=30):
            r, b, l = economy_sim.simulate(cfg, n); return " ".join(economy_sim.warnings(cfg, r, b, l, 8))
        src = [{"name": "s", "amount": 10}]
        self.assertIn("INFLATION", w({"sources": src, "items": [{"name": "x", "cost": 10}]}))
        self.assertIn("IMPOSSIBLE", w({"sources": src, "cap": 50, "items": [{"name": "x", "cost": 100}]}))
        self.assertIn("STARVED", w({"sources": src, "upkeep": [{"name": "u", "amount": 10}], "items": [{"name": "x", "cost": 5}]}))
        self.assertIn("GRIND", w({"sources": src, "items": [{"name": "x", "cost": 200}]}))


class Log(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.f = os.path.join(self.t.name, "design", "decisions.json")
        self.addCleanup(self.t.cleanup)

    def set(self, v, why="w"):
        return run(design_log, "--file", self.f, "set", "hp", v, "--why", why)

    def test_circular_change(self):
        self.assertNotIn("WARNING", self.set(100)); self.assertNotIn("WARNING", self.set(80, "too safe"))
        out = self.set(100)
        self.assertIn("already tried (DEC-001) and abandoned in DEC-002: too safe", out)
        self.assertIn("changed direction 2 times", self.set(85))
        self.assertIn("Nothing logged", self.set(85))
        self.assertEqual(len(json.loads(pathlib.Path(self.f).read_text())["decisions"]), 4)

    def test_forward_progress_is_quiet(self):
        for v in (100, 90, 80, 70):
            self.assertNotIn("WARNING", self.set(v))

    def test_find_render_text_values(self):
        run(design_log, "--file", self.f, "decide", "Cut crafting", "--why", "a | b", "--status", "rejected")
        self.assertIn("Cut crafting", run(design_log, "--file", self.f, "find", "CRAFT"))
        self.set("fast"); self.set("slow"); self.assertIn("WARNING", self.set("fast"))
        run(design_log, "--file", self.f, "render")
        self.assertIn("| hp | fast |", (pathlib.Path(self.f).parent / "DECISIONS.md").read_text())

    def test_broken_file_is_kept(self):
        os.makedirs(os.path.dirname(self.f)); pathlib.Path(self.f).write_text("{oops")
        with self.assertRaises(SystemExit):
            self.set(1)
        self.assertEqual(pathlib.Path(self.f).read_text(), "{oops")


class Impact(unittest.TestCase):
    def test_depth_and_upstream(self):
        s = impact.load()
        direct = {e["to"] for e in s["edges"] if e["from"] == "core-loop-designer"}
        self.assertEqual({r[0] for r in impact.downstream(s, "core-loop-designer", 1)}, direct)
        reached = {r[0] for r in impact.downstream(s, "game-vision-architect")}
        self.assertEqual(set(s["skills"]) - reached - {"game-vision-architect"}, {"design-iteration-tracker"})  # the log takes input from everyone
        self.assertIn("UPSTREAM", run(impact, "change", "game-market-analyst"))

    def test_stale(self):
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t, "design"); d.mkdir()
            (d / "pillars.md").write_text("x"); (d / "vision.md").write_text("x")
            old = time.time() - 100; os.utime(d / "pillars.md", (old, old))
            self.assertIn("older than game-vision-architect", run(impact, "status", "--root", t))
            self.assertIn("Not started", run(impact, "change", "game-vision-architect", "--root", t))


if __name__ == "__main__":
    unittest.main()
