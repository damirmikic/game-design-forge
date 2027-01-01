# Changelog

## 1.1.1 - 2027-01-02

### Fixed

- The hosted MCP server now also answers at its bare address and at `/mcp/`, not only at `/mcp`.

## 1.1.0 - 2027-01-02

### Added

- An MCP server, so the calculators and skills also work in the Claude apps and other MCP clients. See [docs/mcp.md](docs/mcp.md).

## 1.0.0 - 2027-01-01

First release, based on [Claude Game Design Suite](https://github.com/baxatron-git/claude-game-design-suite) (commit `5dd265a`) by baxatron-git, MIT.

### Fixed from the original

- **Wrong cross-references.** The coherence engine mixed two numbering schemes, so its worked examples sent Claude to the wrong skills (19 meant both Aesthetic Direction and GDD Author). Two other skills had leftover old numbers. Skills now refer to each other by name.
- **Connection map that disagreed with itself.** 19 links were listed at one end and missing at the other. One data file now generates both ends.
- **Balance example.** It called two attacks "both viable" with a 64% gap in expected damage, against the skill's own 30-40% limit.
- **Simulation size.** 1,000 runs was given as enough; its ±3.1 point margin is too wide to check a 45-55% win-rate band.
- **Playtest sample size.** "5+ is a pattern" holds for finding problems, not for measuring rates. The two are now separate.
- **Example hooks** that described the wrong games (Yomi, Slay the Spire, Empires of the Undergrowth).
- **Store revenue shares** were hard-coded and go out of date. The skill now has Claude look them up.
- **Missing license file.** The README said MIT, but the text was not included.

### Added

- Eight tested scripts: duel simulation, matchup equilibrium, economy projection, drop odds, dice odds, sample size, change impact and decision log
- Shared project memory in `design/`
- Five skills: `game-feel-tuner`, `multiplayer-social-designer`, `telemetry-designer`, `live-ops-planner`, `player-wellbeing-auditor`
- Four commands and the `exploit-hunter` agent
- Ten project kits and an installer
- A worked example, unit tests, repository validation and CI

### Changed

- Skill descriptions are less than a third as long in total, although there are five more skills. Claude reads every description in every session, so this saves context.
- Skills moved into `skills/`, the standard plugin layout.
- The long architecture document was removed. It repeated the skills and had drifted from them.
