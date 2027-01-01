# MCP server

Gives Claude, or any other MCP client, this repository's calculators and skills as tools.

## Which setup?

| You use | Setup | Saves decisions in your game folder |
|---|---|---|
| Claude Code | [Plugin](../README.md#install), or the local server | Yes |
| Claude Desktop | Local server | Yes |
| claude.ai in a browser or on a phone | Hosted server | No, Claude gives you the text to save |

In Claude Code, install the plugin or the server, not both. They do the same job.

## Local server

Needs [uv](https://docs.astral.sh/uv/getting-started/installation/), which also fetches Python if you lack it, and Git.

**Claude Code**, from your game's folder:

```bash
claude mcp add game-design-forge -- uvx --from git+https://github.com/damirmikic/game-design-forge game-design-forge-mcp --project .
```

**Claude Desktop**: open Settings > Developer > Edit Config, add this with your own folder, and restart the app:

```json
{
  "mcpServers": {
    "game-design-forge": {
      "command": "uvx",
      "args": [
        "--from", "git+https://github.com/damirmikic/game-design-forge",
        "game-design-forge-mcp", "--project", "/full/path/to/your-game"
      ]
    }
  }
}
```

Leave out `--project` and its folder to get only the calculators and skills.

## Hosted server

claude.ai can only reach a server that is on the internet. [`render.yaml`](../render.yaml) sets one up on Render's free plan: create a Blueprint from this repository. Any other host works too:

```bash
pip install .
game-design-forge-mcp --http --host 0.0.0.0 --port 8000
```

Then add `https://your-address/mcp` to Claude as a custom connector.

Free Render services sleep when idle. If Claude says it can't connect, open `https://your-address/health` in a browser, wait until it shows `ok`, and try again.

The hosted server has no login. It stores nothing and cannot open anyone's files, but anyone with the address can use its computing time. Each calculation is stopped after 45 seconds and four run at once. For that reason `--project` is refused with `--http`.

## Tools

| Tool | What it answers |
|---|---|
| `simulate_duels` | Which unit wins, how often, and what would everyone play? |
| `analyze_matchups` | The same, from win rates you measured |
| `simulate_economy` | How long until players can afford this? |
| `drop_odds` | What does a 2% drop cost an unlucky player? |
| `dice_odds` | What are the exact odds of this roll? |
| `estimate_rate` | What could the true rate be, after this playtest? |
| `compare_rates` | Is B really different from A? |
| `plan_sample_size` | How many testers do I need? |
| `chance_to_see_problem` | Will this many testers run into it? |
| `list_skills`, `get_skill` | Which guide fits, and what does it say? |
| `change_impact` | What else does this change affect? |

Only with `--project`:

| Tool | What it does |
|---|---|
| `project_status` | Lists the design files and the ones that look out of date |
| `read_design_file`, `write_design_file` | Opens and saves files in `design/`. Never replaces one unless told to |
| `check_value` | Warns if a value was already tried and abandoned |
| `set_value`, `record_decision` | Adds to the decision log |
| `search_decisions` | Finds earlier decisions |

It also offers five prompts: `start`, `change`, `check`, `debrief` and `exploit-hunter`.
