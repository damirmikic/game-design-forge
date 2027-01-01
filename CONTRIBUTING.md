# Contributing

## Where things live

| To change | Edit |
|---|---|
| A skill's advice | `skills/<name>/SKILL.md`, above the Connections section |
| Connections, kits, tiers, file names | `skills/design-coherence-engine/references/suite.json` |
| README tables and Connections sections | Nothing by hand; they are generated |

After any change:

```bash
python3 tools/build.py
python3 -m unittest discover tests
```

## Adding a skill

1. Create `skills/<name>/SKILL.md` with `name` and `description`.
2. Add it to `suite.json`, with at least one connection and a reason.
3. Add it to the kits that need it.
4. Run `tools/build.py`. It reports anything missing.

## MCP server

`game_design_forge_mcp/server.py` runs the same scripts and serves the same skill files, so most changes need nothing there. If you add a script, give it a tool and add it to `REPLACES`. Test with:

```bash
pip install -e .
python3 -m unittest discover mcp_tests
```

## House rules

- Descriptions start with "Use when", name the situations people actually describe, and stay under 300 characters.
- Refer to skills by name, never by number.
- If something can be calculated, add a script instead of asking Claude to estimate.
- Scripts use only the Python standard library and live inside the skill that uses them.
- Do not write facts that go out of date, such as prices, store fees or laws. Tell Claude to look them up.
