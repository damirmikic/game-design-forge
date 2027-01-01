---
name: design-coherence-engine
description: Use when starting a game design project, when a design change may affect other areas, when two design goals conflict, before a milestone, or when the game "feels off" and nobody knows which part is wrong.
---

# Design Coherence Engine

Connects the other skills. It produces no game content itself: it decides which skills a project needs, works out what a change affects, and resolves conflicts between them.

**Gravity, not waterfall.** Tiers are a natural starting order, not gates. A playtest can overturn the vision, and a new art style can reshape the loop.

## Tools

The skill map lives in `references/suite.json`. Query it instead of recalling connections from memory. Run from the project root, using the path to this skill's directory:

```
python3 <skill-dir>/scripts/impact.py kit                 # list project kits
python3 <skill-dir>/scripts/impact.py kit tabletop        # skills and order for one kit
python3 <skill-dir>/scripts/impact.py status              # which design files exist, which look out of date
python3 <skill-dir>/scripts/impact.py change core-loop-designer --severity structural --root .
```

## Shared memory: the `design/` folder

Each skill reads and writes one file in the game project, such as `design/vision.md` or `design/core-loop.md`. Each skill's Connections section names its files. This is how a decision made today reaches a session next month.

- Read the files a task depends on before asking the designer about things they already decided.
- Mark anything you assumed with `ASSUMPTION:` so it is not mistaken for a decision.
- Update files in place. History belongs in the decision log, not in old copies.

## Operations

### 1. Start a project

1. Run `status`. If design files exist, this is a continuing project: read them and go to the operation that fits.
2. Find out the medium, team size, deadline and business model. Ask only for what is missing.
3. Pick the closest kit and remove what the project does not need. A 48-hour jam needs four skills, not the full set.
4. Begin with the first skill in the kit, or use a non-standard entry (operation 5).

### 2. Check coherence

Run before milestones, after playtest rounds, and whenever something "feels off". Read the files that exist, then check in this order and stop to report when you find a contradiction:

1. **Anchor** — Does each file still serve the vision and pillars?
2. **Loop** — Does the loop produce the feelings in the experience model?
3. **Aesthetic and mechanics** — Do look, sound and feel promise the same game the rules deliver? This is the most common source of "it feels wrong".
4. **Numbers** — Do the economy, balance and rules files use the same values as the decision log?
5. **Scope** — Is anything planned that serves no pillar, or any pillar that nothing planned serves?

Report each problem like this:

```
CONFLICT:  [File A says X] vs [File B says Y]
EFFECT:    [What the player would notice]
OPTIONS:   [Change A / change B / change the pillar, with the cost of each]
SUGGEST:   [One option and why]
```

If nothing conflicts, say so in one line. Do not invent problems to fill the report.

### 3. Propagate a change

1. State exactly what changed, from what, to what.
2. Classify it:
   - **Cosmetic** — names or wording. Assumptions elsewhere still hold.
   - **Structural** — a rule, value or system changed. Direct neighbors need a second look.
   - **Foundational** — the fantasy, a pillar, the identity or the primary loop changed. Everything downstream is in question.
3. Run `impact.py change` with that severity. Add `--root .` to hide areas the project has not started.
4. Go through the list. For each area, read its file and decide: still holds, needs an edit, or needs the designer. Most entries will still hold, so say which ones do.
5. Entries marked `UPSTREAM` are questions, not tasks: does the earlier decision survive this?
6. Log the change with `design-iteration-tracker`.

### 4. Resolve a conflict

1. Name both demands precisely. ("Aesthetic wants a minimal interface; the rules need six visible resources.")
2. Ask which pillar each side serves. If only one serves a pillar, it wins.
3. If both do, the higher-ranked pillar wins.
4. If the ranking does not settle it, ask which outcome better serves the core fantasy.
5. Still tied? Give the designer the trade-off and a recommendation. Sometimes the answer is to change a pillar.
6. Log the result, including the option that lost.

### 5. Start from somewhere other than vision

| Starting point | Path |
|---|---|
| A mechanic | What experience does it create? → what fantasy does that serve? → pillars → aesthetic |
| An art style or mood | What fantasy does it evoke? → pillars → experience → loop |
| A playtest result | Which file's assumption broke? → propagate the change from there |
| A market gap | Who is underserved? → what fantasy do they want? → pillars |
| An existing game | Write down what is already true, mark guesses with `ASSUMPTION:`, then check coherence |

## Coherence engine or iteration tracker?

`design-coherence-engine` looks forward: what needs to change now? `design-iteration-tracker` looks back: what already changed, and why? If the tracker shows the same item changing three times, run a coherence check, because the cause is probably somewhere else.

## Outputs

1. **Active kit** — the skills this project needs, in order
2. **Impact list** — what a change affects and what still holds
3. **Conflict report** — contradictions with options and a recommendation

## Connections
<!-- generated by tools/build.py: edit suite.json instead -->

**Writes:** `design/coherence.md` in the game project.

**Reads first, if the file exists:**

- `design/playtests.md` (`playtest-protocol-designer`) — Findings can trigger re-evaluation
- `design/decisions.json` (`design-iteration-tracker`) — Repeated changes reveal a deeper problem

<!-- end generated -->
