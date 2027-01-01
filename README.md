# Game Design Forge

27 connected game design skills for Claude Code, with real calculators and a design memory that lasts between sessions. For digital, tabletop and hybrid games, from a 48-hour jam to a live service.

Based on [Claude Game Design Suite](https://github.com/baxatron-git/claude-game-design-suite) by baxatron-git. See [CHANGELOG.md](CHANGELOG.md) for what changed.

## Install

In Claude Code:

```
/plugin marketplace add damirmikic/game-design-forge
/plugin install game-design-forge@game-design-forge
```

Then open your game's folder and run:

```
/game-design-forge:start a card game where the deck is your memory
```

**Without the plugin system**, copy a kit into a project:

```bash
git clone https://github.com/damirmikic/game-design-forge.git
python3 game-design-forge/tools/install.py jam-48h path/to/your-game
```

The scripts need Python 3.9 or newer and no other packages.

**In the Claude apps or another MCP client**, use the [MCP server](docs/mcp.md). It offers the same calculators and skills as tools.

## Commands

These come with the plugin install.

| Command | What it does |
|---|---|
| `/game-design-forge:start` | Starts a project, or picks up where you left off |
| `/game-design-forge:change` | Checks a change against past decisions and side effects before you make it |
| `/game-design-forge:check` | Finds contradictions across the whole design |
| `/game-design-forge:debrief` | Turns playtest notes into findings and decisions |

There is also an `exploit-hunter` agent, which reads your rules and tries to break them.

## What makes it useful

**It calculates instead of guessing.**

| Question | Script |
|---|---|
| Which unit wins, and how often? | [`duel_sim.py`](skills/game-balance-analyst/scripts/duel_sim.py) |
| What would everyone play if they played perfectly? | [`matchups.py`](skills/game-balance-analyst/scripts/matchups.py) |
| How long until players can afford this? | [`economy_sim.py`](skills/economy-progression-designer/scripts/economy_sim.py) |
| What does a 2% drop cost an unlucky player? | [`odds.py`](skills/economy-progression-designer/scripts/odds.py) |
| What are the exact odds of this dice rule? | [`dice.py`](skills/rules-formalizer/scripts/dice.py) |
| Did enough people test this? | [`samples.py`](skills/playtest-protocol-designer/scripts/samples.py) |
| What else does this change affect? | [`impact.py`](skills/design-coherence-engine/scripts/impact.py) |
| Have we tried this before? | [`design_log.py`](skills/design-iteration-tracker/scripts/design_log.py) |

**It remembers.** Every skill reads and writes a file in your game's `design/` folder, so next month's session knows what you decided today, and why.

**It warns you about going in circles.** Set a value back to something you already rejected, and the log tells you when you tried it and why you left.

See all of this on a small game in [examples/ember-pass](examples/ember-pass/README.md).

## Kits

You rarely need everything. Kits are starting sets for common projects.

<!-- kits -->
| Kit | For | Skills |
|---|---|---|
| `jam-48h` | 48-hour game jam | 4 |
| `jam-week` | One-week game jam | 7 |
| `action-prototype` | Real-time action prototype | 9 |
| `indie-prototype` | Indie prototype | 11 |
| `publisher-pitch` | Indie with a publisher pitch | 11 |
| `tabletop` | Tabletop prototype | 13 |
| `crowdfunded-tabletop` | Crowdfunded tabletop | 17 |
| `multiplayer` | Online multiplayer | 18 |
| `live-service` | Free-to-play or live service | 19 |
| `full` | Full production | 26 |
<!-- /kits -->

## All skills

Claude picks the right skill from what you ask. You do not need to remember names.

<!-- skills -->
| Skill | What it does |
|---|---|
| **Meta** | |
| [`design-coherence-engine`](skills/design-coherence-engine/SKILL.md) | Finds what a change affects and keeps the design aligned |
| **Foundation** | |
| [`game-vision-architect`](skills/game-vision-architect/SKILL.md) | Core fantasy, personas, hook, vision statement |
| **Identity** | |
| [`design-pillars-architect`](skills/design-pillars-architect/SKILL.md) | 3-5 ranked pillars that constrain every decision |
| [`aesthetic-direction-framework`](skills/aesthetic-direction-framework/SKILL.md) | Visual, audio and tactile identity |
| **Intent** | |
| [`player-experience-modeler`](skills/player-experience-modeler/SKILL.md) | Emotional arcs, motivation, flow targets |
| [`high-concept-pitch-writer`](skills/high-concept-pitch-writer/SKILL.md) | Hook, elevator pitch, concept summary |
| [`game-market-analyst`](skills/game-market-analyst/SKILL.md) | Competitors, gaps, audience, pricing |
| **Structure** | |
| [`core-loop-designer`](skills/core-loop-designer/SKILL.md) | Action cycle, nested loops, attrition risks |
| [`rules-formalizer`](skills/rules-formalizer/SKILL.md) | Precise rules, edge cases, glossary, exact dice odds |
| [`systems-interaction-mapper`](skills/systems-interaction-mapper/SKILL.md) | Feedback loops, emergence, exploits |
| [`economy-progression-designer`](skills/economy-progression-designer/SKILL.md) | Resource flows, curves, drop rates, simulation |
| [`multiplayer-social-designer`](skills/multiplayer-social-designer/SKILL.md) | Player counts, downtime, matchmaking, abuse |
| **Calibration** | |
| [`game-balance-analyst`](skills/game-balance-analyst/SKILL.md) | Duel simulation, matchup equilibrium, balance levers |
| [`game-feel-tuner`](skills/game-feel-tuner/SKILL.md) | Tunable responsiveness, weight and impact values |
| **Substance** | |
| [`narrative-systems-designer`](skills/narrative-systems-designer/SKILL.md) | Story delivery, quests, agency |
| [`level-encounter-planner`](skills/level-encounter-planner/SKILL.md) | Pacing, encounters, difficulty ramps |
| [`world-logic-checker`](skills/world-logic-checker/SKILL.md) | World rules and contradiction checks |
| **Proof** | |
| [`prototype-scope-definer`](skills/prototype-scope-definer/SKILL.md) | Hypothesis, build-or-fake, kill criteria |
| [`playtest-protocol-designer`](skills/playtest-protocol-designer/SKILL.md) | Test plans, questions, sample-size checks |
| [`design-iteration-tracker`](skills/design-iteration-tracker/SKILL.md) | Decision log that warns about circular changes |
| [`ui-ux-systems-designer`](skills/ui-ux-systems-designer/SKILL.md) | Information hierarchy, input, onboarding, accessibility |
| [`telemetry-designer`](skills/telemetry-designer/SKILL.md) | Events and metrics tied to real decisions |
| [`player-wellbeing-auditor`](skills/player-wellbeing-auditor/SKILL.md) | Dark patterns, spending, safety, accessibility |
| **Delivery** | |
| [`gdd-author`](skills/gdd-author/SKILL.md) | Living design document |
| [`scope-feature-prioritizer`](skills/scope-feature-prioritizer/SKILL.md) | MoSCoW, minimum viable game, cut list |
| [`technical-design-bridge`](skills/technical-design-bridge/SKILL.md) | Implementation needs without prescribing solutions |
| [`live-ops-planner`](skills/live-ops-planner/SKILL.md) | Seasons, content burn, rollback and shutdown plans |
<!-- /skills -->

## Limits

- Simulated duels ignore positioning, teamwork and human error. They find suspects; playtests confirm them.
- Claude cannot feel your controls or watch your testers' faces.
- Nothing here is legal advice. Look up the current rules on random rewards, children's data and refunds for each market.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under [MIT](LICENSE).
