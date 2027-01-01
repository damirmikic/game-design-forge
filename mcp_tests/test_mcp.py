"""Talks to the server through a real MCP client. Needs the package: pip install ."""
import json, pathlib, socket, subprocess, sys, tempfile, time, unittest, urllib.request

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from game_design_forge_mcp import server

ROOT = pathlib.Path(__file__).resolve().parent.parent
EX = ROOT / "examples/ember-pass/design"
COMMAND = [sys.executable, "-m", "game_design_forge_mcp.server"]


async def call(client, name, /, **args):
    r = await client.call_tool(name, args)
    return bool(r.is_error), "\n".join(c.text for c in r.content)


class Calculators(unittest.IsolatedAsyncioTestCase):
    async def ok(self, name, **args):
        async with Client(server.build()) as c:
            err, text = await call(c, name, **args)
        self.assertFalse(err, text)
        return text

    async def fails(self, name, **args):
        async with Client(server.build()) as c:
            err, text = await call(c, name, **args)
        self.assertTrue(err, text)
        return text

    async def test_duels_match_the_worked_example(self):
        units = json.loads((EX / "units-v1.json").read_text())["units"]
        out = await self.ok("simulate_duels", units=units)
        self.assertIn("win rate against column", out); self.assertIn("If everyone played optimally", out)
        self.assertNotIn("Wrote", out)

    async def test_matchups(self):
        out = await self.ok("analyze_matchups", options=["A", "B"], winrate=[[.5, .6], [.4, .5]])
        self.assertIn("DOMINATED: B", out)
        self.assertIn("not 1", await self.fails("analyze_matchups", options=["A", "B"], winrate=[[.5, .6], [.6, .5]]))

    async def test_economy(self):
        out = await self.ok("simulate_economy", sources=[{"name": "s", "amount": 10, "last_session": 3}], items=[{"name": "x", "cost": 200}], cap=100)
        self.assertIn("IMPOSSIBLE", out)

    async def test_odds(self):
        self.assertIn("1 in 20 needs over:  148.0 tries", await self.ok("drop_odds", rate=0.02))
        self.assertIn("Worst case:                  80.0", await self.ok("drop_odds", rate=0.02, pity=80))
        await self.ok("drop_odds", rate=0.006, pity=90, soft_pity_from=74, soft_pity_step=0.06, price=2.5)
        self.assertIn("go together", await self.fails("drop_odds", rate=0.02, soft_pity_from=5))

    async def test_dice(self):
        self.assertIn("51.0%", await self.ok("dice_odds", expression="2d20kh1", target=15))
        self.assertIn("cannot read", await self.fails("dice_odds", expression="--help"))
        await self.ok("dice_odds", expression="d6-d4", target=-2)

    async def test_samples(self):
        self.assertIn("40% to 89%", await self.ok("estimate_rate", hits=7, testers=10))
        self.assertIn("Not proven", await self.ok("compare_rates", a_hits=30, a_testers=50, b_hits=22, b_testers=50))
        self.assertIn("per group", await self.ok("plan_sample_size", base_rate=.5, change=-.05))
        self.assertIn("86%", await self.ok("chance_to_see_problem", affected_rate=.33, testers=5))
        self.assertIn("hits", await self.fails("estimate_rate", hits=11, testers=10))

    async def test_slow_calculation_is_stopped(self):
        limit, server.TIMEOUT = server.TIMEOUT, 1
        self.addCleanup(setattr, server, "TIMEOUT", limit)
        self.assertIn("Stopped after 1 seconds", await self.fails("dice_odds", expression="200d1000+200d1000"))


class Skills(unittest.IsolatedAsyncioTestCase):
    async def test_lists_and_tools(self):
        async with Client(server.build()) as c:
            tools = (await c.list_tools()).tools
            self.assertEqual(len(tools), 12)
            for t in tools:
                self.assertTrue(t.title and t.description and t.annotations.read_only_hint, t.name)
            listed = (await call(c, "list_skills"))[1]
            for name in server.SUITE["skills"]:
                self.assertIn(name, listed)
                err, text = await call(c, "get_skill", name=name)
                self.assertFalse(err); self.assertFalse(text.startswith("---")); self.assertIn("cannot see the user's files", text)
            self.assertIn("suggested order", (await call(c, "list_skills", kit="jam-48h"))[1])
            self.assertIn("area(s)", (await call(c, "change_impact", skill="core-loop-designer"))[1])
            self.assertTrue((await call(c, "get_skill", name="../../etc"))[0])

    async def test_every_script_and_tool_name_is_real(self):
        scripts = {p.name for p in server.SKILLS.glob("*/scripts/*.py")}
        self.assertEqual(scripts, set(server.REPLACES))
        with tempfile.TemporaryDirectory() as t:
            async with Client(server.build(pathlib.Path(t))) as c:
                names = {x.name for x in (await c.list_tools()).tools}
        for text in server.REPLACES.values():
            self.assertTrue({w for w in text.replace(",", " ").split() if "_" in w} <= names, text)

    async def test_prompts(self):
        async with Client(server.build()) as c:
            self.assertEqual(len((await c.list_prompts()).prompts), 5)
            r = await c.get_prompt("start", {"details": "a card game about memory"})
            self.assertIn("a card game about memory", r.messages[0].content.text)


class Project(unittest.IsolatedAsyncioTestCase):
    async def test_memory(self):
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            async with Client(server.build(root)) as c:
                async def ok(name, **a):
                    err, text = await call(c, name, **a); self.assertFalse(err, text); return text
                self.assertIn("No design files", await ok("project_status"))
                await ok("set_value", parameter="hp", value="100", why="first guess")
                await ok("set_value", parameter="hp", value="80", why="--too safe")
                self.assertIn("--too safe", await ok("check_value", parameter="hp", value="100"))
                await ok("set_value", parameter="offset", value="-5", why="w")
                await ok("record_decision", title="-Cut crafting", why="no pillar", status="rejected", tags=["scope"])
                self.assertIn("Cut crafting", await ok("search_decisions", text="CRAFT"))
                self.assertEqual(len((await ok("search_decisions")).splitlines()), 4)
                self.assertIn("| hp | 80 |", (root / "design/DECISIONS.md").read_text(encoding="utf-8"))

                self.assertTrue((await call(c, "read_design_file", skill="game-vision-architect"))[0])
                await ok("write_design_file", skill="game-vision-architect", content="Vižn")
                self.assertTrue((await call(c, "write_design_file", skill="game-vision-architect", content="b"))[0])
                self.assertEqual(await ok("read_design_file", skill="game-vision-architect"), "Vižn\n")
                await ok("write_design_file", skill="game-vision-architect", content="b", overwrite=True)
                self.assertTrue((await call(c, "write_design_file", skill="design-iteration-tracker", content="x", overwrite=True))[0])
                self.assertIn("vision.md", await ok("project_status"))


class Transports(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        with tempfile.TemporaryDirectory() as t:
            params = StdioServerParameters(command=COMMAND[0], args=[*COMMAND[1:], "--project", t])
            async with Client(stdio_client(params)) as c:
                self.assertEqual(len((await c.list_tools()).tools), 19)
                self.assertIn("51.0%", (await call(c, "dice_odds", expression="2d20kh1", target=15))[1])

    async def test_http(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
        proc = subprocess.Popen([*COMMAND, "--http", "--port", str(port)])
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for _ in range(100):
                try:
                    self.assertEqual(opener.open(f"http://127.0.0.1:{port}/health").read(), b"ok"); break
                except OSError:
                    time.sleep(.1)
            for path in ("/mcp", "/mcp/", "/", ""):
                async with Client(f"http://127.0.0.1:{port}{path}") as c:
                    self.assertEqual(len((await c.list_tools()).tools), 12, path)
                    self.assertIn("51.0%", (await call(c, "dice_odds", expression="2d20kh1", target=15))[1])
        finally:
            proc.terminate(); proc.wait(10)

    def test_http_refuses_project(self):
        r = subprocess.run([*COMMAND, "--http", "--project", "."], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2); self.assertIn("no login", r.stderr)


if __name__ == "__main__":
    unittest.main()
