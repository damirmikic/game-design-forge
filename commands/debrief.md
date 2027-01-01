---
description: Turn playtest notes into findings and decisions
argument-hint: "[paste notes, or give a file path]"
---

Playtest notes: $ARGUMENTS

1. Load `playtest-protocol-designer`. If there are no notes, ask for them.
2. Separate what players **did** from what they **said** and from what the observer **concluded**. Trust them in that order.
3. Group the findings. For each one give how many testers hit it, the severity, and the likely cause.
4. Check any claim about a rate or a comparison with `samples.py`. Say plainly when the sample is too small.
5. Compare the results with the hypothesis and kill criteria in `design/prototype.md`, if it exists. Say whether it passed, failed or was not tested.
6. Suggest at most three changes. Testers are good at finding problems and less good at fixing them, so treat their suggested fixes as clues.
7. Add the findings to `design/playtests.md`. Use `/game-design-forge:change` for each change the designer accepts.
