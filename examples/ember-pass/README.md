# Example: Ember Pass

A small invented tactics game, used to show what the scripts do. Every number below is real output from this folder. Run the commands from `examples/ember-pass`.

## 1. Three units that look fair

On paper the first version ([units-v1.json](design/units-v1.json)) is a neat triangle: the Warden has armor, the Lampmage pierces it, the Scout strikes twice.

```
python3 ../../skills/game-balance-analyst/scripts/duel_sim.py design/units-v1.json --trials 20000 --out matchups.json
python3 ../../skills/game-balance-analyst/scripts/matchups.py matchups.json
```

| Version | Warden beats Lampmage | Warden beats Scout | Lampmage beats Scout | Optimal field |
|---|---|---|---|---|
| v1 | 70% | 97% | 33% | 100% Warden |
| [v2](design/units-v2.json) | 32% | 68% | 32% | 34% / 33% / 33% |

In v1 there is no reason to play anything except the Warden, which breaks the pillar "Nobody is spare". Four small number changes give every unit one good and one bad matchup.

These are 1v1 duels without positioning or light. They show that v1 is broken. They do not prove that v2 is fun; that needs players.

## 2. An economy that fixes one problem and creates another

```
python3 ../../skills/economy-progression-designer/scripts/economy_sim.py design/economy-v1.json --sessions 40
python3 ../../skills/economy-progression-designer/scripts/economy_sim.py design/economy-v2.json --sessions 40
```

- **v1** warns of a grind: 11 sessions of saving for the storm cloak.
- **v2** removes the grind, then warns of inflation: nothing is left to buy after session 26.

That is left open on purpose. The next question is for the designer: does the game end around session 26, or does it need something worth buying after that?

## 3. A log that remembers

```
python3 ../../skills/design-iteration-tracker/scripts/design_log.py check warden_hp 40
```

```
WARNING: 40 was already tried (DEC-004) and abandoned in DEC-005: Warden won 70% against Lampmage and 97% against Scout
```

The full log is in [DECISIONS.md](design/DECISIONS.md).
