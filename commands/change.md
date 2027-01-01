---
description: Check a design change for history and side effects before making it
argument-hint: "[what you want to change, and why]"
---

Proposed change: $ARGUMENTS

1. Load `design-iteration-tracker`. Search the log with `find`, and use `check` if a specific value is changing. Show every warning.
2. Load `design-coherence-engine`, classify the change as cosmetic, structural or foundational, and run `impact.py change` with `--root .`.
3. Read the affected files. Say which still hold, which need an edit, and which need a decision from the designer.
4. If numbers changed in balance, economy or dice rules, run the matching script before and after, and show the difference.
5. Ask for approval, then edit the files and log the change. If no reason was given, ask for it. Do not invent one.
