# Meal Planner: a Claude Skill for busy families

A Claude Skill that turns a short family profile (allergies, dislikes, budget, weeknight cooking time) into a 7-day dinner plan and one grocery list grouped by store aisle. A small script checks every plan before Claude shows it.

![Meal planner demo](examples/screenshot.png)

## Why a checker script?

Language models are good at planning meals and bad at guaranteeing rules. "Usually avoids nuts" isn't good enough when a child has a nut allergy. So the skill doesn't rely on Claude's judgment for the rules that matter:

1. Claude drafts the plan as structured data (`plan.json`).
2. `scripts/check_plan.py` checks it against the family profile:
   - **allergies**, including foods that contain them (pesto and almond butter count as tree nuts)
   - **avoided foods**
   - **weekly budget**
   - **weeknight cooking time**
   - **no repeated dinners**
   - **every ingredient is on the grocery list or in the pantry**
3. If anything fails, Claude fixes the plan and runs the check again. The plan is shown only after `ALL CHECKS PASSED`.

Example: the real plan in [`examples/plan.json`](examples/plan.json) passes. A deliberately broken copy, [`examples/broken-plan.json`](examples/broken-plan.json), gets caught:

```
FAIL  ALLERGY (tree nuts) in Monday: Mild chicken fajita rice bowls: almond
FAIL  ALLERGY (tree nuts) in grocery item "pesto": pesto
FAIL  AVOIDED FOOD (mushrooms) in Tuesday: Spaghetti with meat sauce with mushrooms
FAIL  BUDGET: estimated 168.50 is over the 160.00 limit
FAIL  TIME: Wednesday takes 55 min (limit 30)
FAIL  MISSING from grocery list: almond butter
6 CHECK(S) FAILED
```

## What's in the folder

```
meal-planner/
├── SKILL.md                     # instructions Claude follows (find profile → plan → check → show)
├── templates/profile.md         # the family profile, filled in on first use
├── reference/allergen-names.md  # which foods contain which allergen
├── reference/aisles.md          # grocery list order
└── scripts/check_plan.py        # the rule checker (Python standard library only)
examples/                        # a real run: profile, plan, check output, meal plan, screenshot
```

The family's information lives in a `family/` folder in their own workspace, not inside the skill, so the same skill works for any household and their data stays in their own files.

## Install

**Claude apps (claude.ai / desktop):** download `meal-planner.zip`, then upload it in the Skills section of Claude's settings. Code execution must be turned on.

**Claude Code:** copy the `meal-planner/` folder into `~/.claude/skills/` (or `.claude/skills/` in a project).

Then ask: *"Plan our dinners for next week."* On first use, Claude asks a few questions to fill in the family profile.

## Security and privacy

What this skill can and can't do:

| | |
|---|---|
| Files it reads | the family's `family/profile.md` and its own reference files |
| Files it writes | `family/plan.json` and `family/meal-plan.md` |
| Network access | none; the script makes no web requests and the instructions forbid browsing |
| Purchases | none; it gives the grocery list to paste into a store app and never orders |
| Dependencies | none; Python standard library only, about 165 readable lines |
| Credentials | none needed, none read |

How I review a third-party skill before using it (and how this one was built):

1. **Read every file**, especially scripts. Skills can run code, so they get the same review as any code you'd run on your machine.
2. **Check what it can reach:** file paths, network calls (`requests`, `urllib`, `curl`), shell commands, environment variables.
3. **Look for hidden instructions** in `SKILL.md` and reference files: text that tells Claude to fetch URLs, send data or ignore the user.
4. **Prefer scripts with few or no dependencies**, so there's less to audit.
5. **Test with a known-bad input** to confirm the guardrails actually fail when they should (see the broken plan above).

## Limits

- This gives meal ideas, not medical or nutrition advice. For severe allergies, always check product labels for "may contain" warnings.
- Prices are estimates. Real store totals will differ.
- The allergen list covers the common allergens. For an allergy that isn't listed, the checker matches the allergy's name only, and Claude asks which other foods contain it.
- Broad preferences like "spicy food" are handled by Claude's judgment. The script only catches named foods.
