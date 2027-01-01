---
name: multiplayer-social-designer
description: Use when a game has more than one player, tabletop or online - player counts, downtime, co-op roles, kingmaking, matchmaking, queue times, netcode choice, trading, chat, griefing or toxicity.
---

# Multiplayer and Social Designer

Other players are the best content a game can have and the hardest to control. This skill designs how people meet, play together, get in each other's way and come back.

## 1. Choose the relationship

| Model | The fun is in | Typical failure |
|---|---|---|
| Co-op | Shared problem, complementary roles | One expert tells everyone what to do |
| Head to head | Reading the opponent | Skill gap makes the result obvious |
| Free for all | Shifting alliances | Kingmaking, ganging up on the leader |
| Teams | Belonging, coordination | Blaming teammates |
| Asymmetric | Different experiences at one table | One role is much harder to fill or play |
| Parallel or asynchronous | Comparison, low pressure | Other players feel like scenery |

## 2. Player count and downtime

For turn-based games, calculate the wait before building anything:

```
downtime per round = (players - 1) × average turn time
game length        = players × average turn time × rounds
```

Five players with 2-minute turns means 8 minutes of waiting each round. If downtime passes about 3 minutes, shorten turns, let players act during others' turns, or play simultaneously.

Fill in every supported count. Do not print "2-6 players" on the strength of tests with four.

```
COUNT   TESTED?   GAME LENGTH   DOWNTIME   WHAT CHANGES AT THIS COUNT
2       [yes/no]  [min]         [min]      [e.g. no trading partner]
```

## 3. Structural problems to check

- **Quarterbacking** (co-op): hidden information, simultaneous action, time pressure or personal goals stop one player from running everyone's turn.
- **Kingmaking**: can a player who cannot win decide who does? Hidden scores, fewer late direct attacks or playing for placement reduce it.
- **Runaway leader**: does winning early make winning later easier? Map the loop with `systems-interaction-mapper`.
- **Elimination**: how long does a player who is out have to wait? Over about 10 minutes, redesign it.
- **Dropouts**: what happens when someone leaves mid-game? Decide for every mode: bot, pause, forfeit or shrink.

## 4. Online: can you fill a match?

Every mode, region and rank split divides the same crowd.

```
players per queue = players searching now ÷ (regions × modes × platform pools × skill bands)
```

Example: 2,000 searching, split over 4 regions, 3 modes and 5 skill bands, leaves about 33 per queue. That cannot support a 10-player match at fair skill. Small games should launch with one queue, and have bots, asynchronous play or friend lobbies ready for quiet hours.

Expected result between two Elo-style ratings:

```
expected score for A = 1 / (1 + 10^((rating_B - rating_A) / 400))
```

A 200-point gap is about a 76% win chance. Decide the widest gap you will accept and how it grows with waiting time.

## 5. Online: network model shapes design

Choose early. Changing it later usually means rewriting the game.

| Model | Suits | Design consequence |
|---|---|---|
| Turn-based or asynchronous | Cards, strategy | Needs turn timers and notifications |
| Lockstep | Strategy with many units | Simulation must be deterministic; the slowest player sets the pace |
| Rollback | Fighting, small action games | Deterministic; short action start-ups hide corrections |
| Server authoritative with prediction | Shooters, larger action games | Server costs; decide whose view wins when players disagree |
| Player hosted | Co-op, small budgets | Host advantage, and the host leaving ends the game |

Hand the requirement to `technical-design-bridge`. Do not choose the library here.

## 6. Abuse and safety

For each way players can affect each other, ask how someone would use it to hurt a stranger.

```
CHANNEL        ABUSE                       DESIGN LIMIT              PLAYER TOOL
Voice/text     Harassment                  Off with strangers        Mute, block, report
Friendly fire  Griefing teammates          Reduced or off            Vote kick
Trading        Scams, real-money selling   Confirm screen, limits    Trade history
Names/images   Hate content                Filter, review            Report
```

- Mute and block must take two steps or fewer, and work during a match.
- Default to limited communication: preset phrases and pings give most of the coordination at a fraction of the risk.
- Reward good behavior instead of only punishing bad behavior.
- If children may play, treat contact with strangers as a launch blocker for `player-wellbeing-auditor`.

## Workflow

1. Pick the relationship model that fits the experience target.
2. Calculate downtime and length for every player count.
3. Check the structural problems and write down the chosen fix for each.
4. Online: calculate queue size from a pessimistic player count, then choose the network model.
5. List the abuse channels and their limits.
6. Plan a playtest for the lowest, the most common and the highest player count.

## Outputs

1. **Social model** — relationship type and why it fits
2. **Player count table** — length, downtime and differences for each count
3. **Structural fixes** — quarterbacking, kingmaking, runaway leader, elimination, dropouts
4. **Online plan** — queues, rating, network model and low-population plan
5. **Abuse table** — channels, limits and player tools

## Connections
<!-- generated by tools/build.py: edit suite.json instead -->

**Writes:** `design/multiplayer.md` in the game project.

**Reads first, if the file exists:**

- `design/experience.md` (`player-experience-modeler`) — Motivation profile sets the social model
- `design/core-loop.md` (`core-loop-designer`) — Turn and session shape set downtime and group size

**Re-check when this changes:**

- `rules-formalizer` — Turn order, trading and elimination become rules
- `game-balance-analyst` — Player count and teams change balance
- `player-wellbeing-auditor` — Contact between players creates abuse risks
- `technical-design-bridge` — Networking and matchmaking requirements

<!-- end generated -->
