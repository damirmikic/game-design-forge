"""MCP server for Game Design Forge: the calculators, the skills and the design memory as tools.

  game-design-forge-mcp                          calculators and skills over stdio
  game-design-forge-mcp --project path/to/game   also read and write that game's design/ folder
  game-design-forge-mcp --http                   calculators and skills over Streamable HTTP, at /mcp

Every calculation runs the same script that the skills use, in its own process with a time limit.
"""
import argparse, json, os, pathlib, re, subprocess, sys, tempfile
from typing import Annotated, Literal

import anyio
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field
from starlette.responses import PlainTextResponse

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE / "data" if (HERE / "data").is_dir() else HERE.parent  # installed package, or a clone
SKILLS = ROOT / "skills"
SUITE = json.loads((SKILLS / "design-coherence-engine/references/suite.json").read_text(encoding="utf-8"))
VERSION = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
TIMEOUT = 45  # seconds for one calculation
SLOTS = anyio.Semaphore(4)  # calculations running at once

INSTRUCTIONS = """Game design help: exact calculators plus 27 written design guides (skills).
Use the calculators instead of estimating odds, balance, economies or sample sizes.
Before design work, call list_skills, then get_skill for the one that fits, and follow it."""

# What to call here when a guide mentions a script. None of these scripts exist on the user's side.
REPLACES = {
    "duel_sim.py": "simulate_duels", "matchups.py": "analyze_matchups", "economy_sim.py": "simulate_economy",
    "odds.py": "drop_odds", "dice.py": "dice_odds",
    "samples.py": "estimate_rate, compare_rates, plan_sample_size or chance_to_see_problem",
    "impact.py": "list_skills (for kit) or change_impact (for change)",
    "design_log.py": "check_value, set_value, record_decision or search_decisions",
}
PROJECT_ONLY = {"design_log.py"}

READ = ToolAnnotations(read_only_hint=True, open_world_hint=False)
ADD = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)
WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=False)

Rate = Annotated[float, Field(ge=0, le=1)]
SkillName = Literal[tuple(SUITE["skills"])]
KitName = Literal[tuple(SUITE["kits"])]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Unit(Strict):
    hp: float = Field(gt=0)
    hit: Rate = Field(description="Chance to hit, 0 to 1")
    damage: str = Field(description="Like 2d6+3, d8 or 5", max_length=20)
    armor: float = Field(0, description="Subtracted from each hit")
    pierce: bool = Field(False, description="Ignores armor")
    attacks: int = Field(1, ge=1, le=20, description="Attacks per round")
    speed: float = Field(0, description="Higher always strikes first; equal is random")


class Flow(Strict):
    name: str
    amount: float = Field(ge=0, description="Per session")
    growth: float = Field(0, ge=-1, le=10, description="Change per session, compounding. 0.05 = +5%")
    first_session: int = Field(1, ge=1)
    last_session: int | None = Field(None, ge=1)

    def entry(self):
        end = {} if self.last_session is None else {"to": self.last_session}
        return {"name": self.name, "amount": self.amount, "growth": self.growth, "from": self.first_session, **end}


class Item(Strict):
    name: str
    cost: float = Field(ge=0)


async def script(name, *args):
    """Run one of the repository's scripts and return what it prints."""
    path = next(SKILLS.glob(f"*/scripts/{name}"))
    try:
        async with SLOTS:
            with anyio.fail_after(TIMEOUT):
                r = await anyio.run_process([sys.executable, str(path), *map(str, args)], check=False,
                                            stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"})
    except TimeoutError:
        raise ToolError(f"Stopped after {TIMEOUT} seconds. Try a smaller calculation.") from None
    out, err = (b.decode("utf-8", "replace").replace("\r\n", "\n").strip() for b in (r.stdout, r.stderr))
    if r.returncode:
        raise ToolError(err.splitlines()[-1] if err else "The calculation failed.")
    return out


def option(name, value):
    """--name=value, so that a value starting with a dash is never read as an option."""
    return [] if value is None else [f"--{name}={value}"]


def dump(folder, name, data):
    path = pathlib.Path(folder, name)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def guide(path, project, arguments=None):
    """A skill, command or agent file without its frontmatter, with its scripts mapped to tools."""
    text = re.sub(r"\A---\n.*?\n---\n+", "", path.read_text(encoding="utf-8"), flags=re.S)
    if arguments is not None:
        text = text.replace("$ARGUMENTS", arguments or "(nothing given)")
    used = [s for s in REPLACES if re.search(rf"\b{re.escape(s)}", text)]
    notes = ["This guide was written for Claude Code. Here, load another skill with get_skill."]
    notes += [f"Instead of `{s}`, call {REPLACES[s]}." for s in used if project or s not in PROJECT_ONLY]
    if project:
        notes.append("Instead of `impact.py status`, call project_status. Read and write `design/` files with "
                     "read_design_file and write_design_file.")
    else:
        notes.append("This server cannot see the user's files. Use your own file tools for `design/` files and the "
                     "decision log. Without any, ask for what you need and give the user the finished text to save.")
    return text.rstrip() + "\n\n## Using this guide through MCP\n\n" + "\n".join("- " + n for n in notes)


def build(project=None):
    """The server. With a project folder it also gets the tools that touch files."""
    mcp = MCPServer("game-design-forge", title="Game Design Forge", version=VERSION, instructions=INSTRUCTIONS,
                    website_url="https://github.com/damirmikic/game-design-forge", log_level="WARNING")

    def tool(title, kind=READ):
        return mcp.tool(title=title, annotations=kind, structured_output=False)

    # --- calculators

    @tool("Simulate duels")
    async def simulate_duels(
        units: Annotated[dict[str, Unit], Field(min_length=2, max_length=12, description="Unit name to stats")],
        trials: Annotated[int, Field(ge=100, le=50000, description="Duels per pair")] = 10000,
        max_rounds: Annotated[int, Field(ge=1, le=500)] = 100,
        seed: int = 1,
    ) -> str:
        """Win rate of every unit against every other, then what players would pick if they played perfectly.

        Use when units, cards, classes or builds may be over- or underpowered. Each round both sides attack.
        Ignores positioning, teamwork and human error. A duel that reaches max_rounds is half a win each."""
        with tempfile.TemporaryDirectory() as t:
            src = dump(t, "units.json", {"units": {k: u.model_dump() for k, u in units.items()}})
            out = pathlib.Path(t, "matchups.json")
            table = await script("duel_sim.py", src, f"--trials={trials}", f"--max-rounds={max_rounds}", f"--seed={seed}", f"--out={out}")
            return table.split("\n\nWrote ")[0] + "\n\n" + await script("matchups.py", out)

    @tool("Analyze matchups")
    async def analyze_matchups(
        options: Annotated[list[str], Field(min_length=2, max_length=30)],
        winrate: Annotated[list[list[Rate]], Field(description="winrate[i][j] is how often option i beats option j, 0 to 1. Mirrored cells add to 1, the diagonal is 0.5")],
    ) -> str:
        """Dominated options, hard counters and the optimal mix, from win rates you already have.

        Use with win rates measured in real play or playtests. For unit stats, use simulate_duels instead."""
        with tempfile.TemporaryDirectory() as t:
            return await script("matchups.py", dump(t, "m.json", {"options": options, "winrate": winrate}))

    @tool("Simulate economy")
    async def simulate_economy(
        sources: Annotated[list[Flow], Field(min_length=1, max_length=50, description="Income")],
        items: Annotated[list[Item], Field(max_length=200, description="Bought in this order, each as soon as it is affordable")],
        upkeep: Annotated[list[Flow], Field(max_length=50, description="Recurring costs")] = [],
        start: Annotated[float, Field(ge=0)] = 0,
        cap: Annotated[float | None, Field(ge=0, description="Most currency a player can hold")] = None,
        reserve: Annotated[float, Field(ge=0, description="Currency the player never spends")] = 0,
        sessions: Annotated[int, Field(ge=1, le=1000)] = 50,
        max_gap: Annotated[int, Field(ge=1, description="Sessions of saving before it counts as a grind")] = 8,
    ) -> str:
        """Project one currency over many play sessions: balance, when each item is affordable, and warnings.

        Warns about grind, inflation, debt, unreachable items and currency lost to the cap."""
        cfg = {"start": start, "cap": cap, "reserve": reserve, "sources": [f.entry() for f in sources],
               "upkeep": [f.entry() for f in upkeep], "items": [i.model_dump() for i in items]}
        with tempfile.TemporaryDirectory() as t:
            return await script("economy_sim.py", dump(t, "e.json", cfg), f"--sessions={sessions}",
                                f"--every={max(5, sessions // 20)}", f"--max-gap={max_gap}")

    @tool("Drop odds")
    async def drop_odds(
        rate: Annotated[float, Field(gt=0, le=1, description="Chance per try. 2% is 0.02")],
        pity: Annotated[int | None, Field(ge=1, description="Guaranteed on this try")] = None,
        soft_pity_from: Annotated[int | None, Field(ge=1, description="Try at which the rate starts rising. Needs soft_pity_step")] = None,
        soft_pity_step: Annotated[float | None, Field(gt=0, le=1, description="Added to the rate on each try from then on")] = None,
        collect: Annotated[int | None, Field(ge=1, le=100, description="Complete a set of this many equally likely items. Not with pity")] = None,
        price: Annotated[float | None, Field(gt=0, description="Cost of one try, to show money too")] = None,
    ) -> str:
        """The real cost of a random drop or loot box, for average and unlucky players. Exact, not simulated.

        Always give the user the unlucky-player numbers next to the average."""
        return await script("odds.py", f"--rate={rate}", *option("pity", pity), *option("soft", soft_pity_from),
                            *option("step", soft_pity_step), *option("collect", collect), *option("price", price))

    @tool("Dice odds")
    async def dice_odds(
        expression: Annotated[str, Field(min_length=1, max_length=60, description="Like 2d6+3, 2d20kh1 (keep highest 1), 4d6kl3 (keep lowest 3) or d6-d4")],
        target: Annotated[int | None, Field(description="Also give the chance of this total, or this many successes, or more")] = None,
        success: Annotated[int | None, Field(ge=1, description="Dice pool: count dice showing this or higher instead of adding them")] = None,
    ) -> str:
        """Exact probabilities of a dice roll: mean, spread, full distribution and the chance to reach a target."""
        return await script("dice.py", *option("target", target), *option("success", success), "--", expression)

    @tool("Estimate a rate from a playtest")
    async def estimate_rate(hits: Annotated[int, Field(ge=0)], testers: Annotated[int, Field(ge=1)]) -> str:
        """The range the true rate could be in, when `hits` of `testers` did something. 95% confidence."""
        return await script("samples.py", "ci", f"--hits={hits}", f"--n={testers}")

    @tool("Compare two playtest groups")
    async def compare_rates(
        a_hits: Annotated[int, Field(ge=0)], a_testers: Annotated[int, Field(ge=1)],
        b_hits: Annotated[int, Field(ge=0)], b_testers: Annotated[int, Field(ge=1)],
    ) -> str:
        """Is the difference between group A and group B real, or could it be chance?"""
        return await script("samples.py", "compare", f"--a={a_hits}/{a_testers}", f"--b={b_hits}/{b_testers}")

    @tool("Plan a playtest's size")
    async def plan_sample_size(
        base_rate: Annotated[float, Field(gt=0, lt=1, description="Rate today")],
        change: Annotated[float, Field(gt=-1, lt=1, description="Smallest change worth detecting. 0.05 = 5 points up")],
        power: Annotated[float, Field(ge=0.5, le=0.99, description="Chance to detect it if it is real")] = 0.8,
    ) -> str:
        """Testers needed per group to detect a change in a rate."""
        return await script("samples.py", "plan", f"--base={base_rate}", f"--lift={change}", f"--power={power}")

    @tool("Chance to see a problem")
    async def chance_to_see_problem(
        affected_rate: Annotated[Rate, Field(description="Share of players the problem affects")],
        testers: Annotated[int, Field(ge=1)],
    ) -> str:
        """Chance that at least one tester runs into a problem."""
        return await script("samples.py", "find", f"--rate={affected_rate}", f"--n={testers}")

    # --- skills

    @tool("List design skills")
    def list_skills(kit: KitName | None = None) -> str:
        """The written design guides: what each is for and the file it produces. Give a kit to get only the
        skills for that kind of project, in suggested order. Read one with get_skill."""
        names = SUITE["kits"][kit]["skills"] if kit else SUITE["skills"]
        rows = [f"- {n}: {SUITE['skills'][n]['purpose']} -> {SUITE['skills'][n]['artifact']}" for n in names]
        if kit:
            return f"{SUITE['kits'][kit]['title']}, suggested order:\n" + "\n".join(rows)
        return "\n".join(rows + ["", "Kits:"] + [f"- {k}: {v['title']} ({len(v['skills'])} skills)" for k, v in SUITE["kits"].items()])

    @tool("Read a design skill")
    def get_skill(name: SkillName) -> str:
        """The full text of one design guide. Read it before doing that kind of design work, then follow it."""
        return guide(SKILLS / name / "SKILL.md", project)

    @tool("Impact of a change")
    async def change_impact(
        skill: Annotated[SkillName, Field(description="The design area that changed")],
        severity: Annotated[Literal["cosmetic", "structural", "foundational"], Field(
            description="cosmetic: wording. structural: a rule, value or system. foundational: the fantasy, a pillar or the main loop")] = "structural",
    ) -> str:
        """Which other parts of a game's design to re-check after a change, and why."""
        root = option("root", project)
        return await script("impact.py", "change", f"--severity={severity}", *root, "--", skill)

    # --- prompts: the plugin's commands and its agent

    def add_prompt(path, name, title, description):
        @mcp.prompt(name=name, title=title, description=description)
        def prompt(details: str = "") -> str:
            return guide(path, project, details)

    add_prompt(ROOT / "commands/start.md", "start", "Start or resume a game design", "Start or resume a project from an idea in any form")
    add_prompt(ROOT / "commands/change.md", "change", "Check a design change", "Check a change against history and side effects before making it")
    add_prompt(ROOT / "commands/check.md", "check", "Check the whole design", "Find contradictions across the design")
    add_prompt(ROOT / "commands/debrief.md", "debrief", "Debrief a playtest", "Turn playtest notes into findings and decisions")
    add_prompt(ROOT / "agents/exploit-hunter.md", "exploit-hunter", "Hunt for exploits", "Try to break the game's rules, economy or balance")

    if project:
        add_project_tools(tool, project)
    return mcp


def add_project_tools(tool, project):
    log_file = option("file", project / "design/decisions.json")
    artifact = lambda skill: project / SUITE["skills"][skill]["artifact"]
    Text = Annotated[str, Field(min_length=1)]

    @tool("Project status")
    async def project_status() -> str:
        """Which design files this game has, and which look out of date. Call this first when resuming a project."""
        return await script("impact.py", "status", f"--root={project}")

    @tool("Read a design file")
    def read_design_file(skill: SkillName) -> str:
        """Read the design file that a skill produces in this game's design/ folder."""
        try:
            return artifact(skill).read_text(encoding="utf-8")
        except FileNotFoundError:
            raise ToolError(f"{SUITE['skills'][skill]['artifact']} does not exist yet.") from None

    @tool("Write a design file", WRITE)
    def write_design_file(
        skill: SkillName, content: Text,
        overwrite: Annotated[bool, Field(description="Replace the file if it exists. Read it first and keep what still holds")] = False,
    ) -> str:
        """Save the design file that a skill produces in this game's design/ folder."""
        if skill == "design-iteration-tracker":
            raise ToolError("The decision log has its own tools: set_value and record_decision.")
        path, rel = artifact(skill), SUITE["skills"][skill]["artifact"]
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(path, "w" if overwrite else "x", encoding="utf-8") as f:
                f.write(content.rstrip() + "\n")
        except FileExistsError:
            raise ToolError(f"{rel} already exists. Read it, then call again with overwrite set to true.") from None
        return f"Saved {rel}"

    @tool("Check a value against history")
    async def check_value(parameter: Text, value: Text) -> str:
        """Was this value already tried and abandoned? Call before changing any tuned number. Changes nothing."""
        return await script("design_log.py", *log_file, "check", "--", parameter, value)

    @tool("Log a value change", ADD)
    async def set_value(
        parameter: Annotated[str, Field(min_length=1, description="Like player_health. Use the same name every time")],
        value: Text,
        why: Annotated[str, Field(min_length=1, description="The designer's reason. Ask for it; never invent one")],
        source: Annotated[str | None, Field(description="Evidence, like a playtest id")] = None,
    ) -> str:
        """Record a new value in the decision log, with a warning if the design is going in circles."""
        out = await script("design_log.py", *log_file, "set", f"--why={why}", *option("source", source), "--", parameter, value)
        return await rendered(out)

    @tool("Log a decision", ADD)
    async def record_decision(
        title: Text,
        why: Annotated[str, Field(min_length=1, description="The designer's reason. Ask for it; never invent one")],
        status: Literal["accepted", "rejected", "reverted", "superseded", "open"] = "accepted",
        source: str | None = None,
        tags: list[str] = [],
    ) -> str:
        """Record a design decision that is not a single value, including ideas that were rejected."""
        out = await script("design_log.py", *log_file, "decide", f"--why={why}", f"--status={status}",
                           *option("source", source), f"--tags={','.join(tags)}", "--", title)
        return await rendered(out)

    @tool("Search past decisions")
    async def search_decisions(text: Annotated[str, Field(description="Word to look for. Empty lists everything")] = "") -> str:
        """Find earlier decisions and values. Call before proposing an idea, in case it was already rejected."""
        return await script("design_log.py", *log_file, "find", "--", text)

    async def rendered(out):
        await script("design_log.py", *log_file, "render")  # keeps DECISIONS.md, the readable copy, current
        return out


def http_app(mcp, host):
    @mcp.custom_route("/health", methods=["GET"])
    async def health(_):
        return PlainTextResponse("ok")
    app = mcp.streamable_http_app(stateless_http=True, json_response=True, host=host, max_request_body_size=1_000_000)

    async def any_address(scope, receive, send):
        # People paste the bare address or add a slash. Answer there too, because clients give up on a 404 or a redirect.
        if scope["type"] == "http" and scope["path"] in ("/", "/mcp/"):
            scope = {**scope, "path": "/mcp", "raw_path": b"/mcp"}
        await app(scope, receive, send)
    return any_address


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", type=pathlib.Path, help="game folder whose design/ files the server may read and write")
    p.add_argument("--http", action="store_true", help="serve over HTTP instead of stdio")
    p.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to accept connections from other machines")
    p.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    a = p.parse_args(argv)
    if a.project and a.http:
        p.error("--project works only without --http: the HTTP server has no login, so anyone could edit your files")
    if a.project and not a.project.is_dir():
        p.error(f"no such folder: {a.project}")
    mcp = build(a.project.resolve() if a.project else None)
    if a.http:
        import uvicorn
        uvicorn.run(http_app(mcp, a.host), host=a.host, port=a.port)  # logs each request, to see why a client fails
    else:
        mcp.run()


if __name__ == "__main__":
    main()
