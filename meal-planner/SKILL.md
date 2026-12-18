---
name: meal-planner
description: Plans a family's weekly meals and builds the matching grocery list from a family profile file (allergies, dislikes, budget, cooking time). Use when the user asks to plan meals, make a weekly menu, write a grocery or shopping list, or asks "what should we eat this week".
---

# Meal planner

Turn the family's profile into a 7-day dinner plan and one grocery list, then check the plan against the family's rules with a script before showing it.

## 1. Find the family profile

Look for `family/profile.md` in the user's working folder.

- **Found:** read it. Treat **Allergies** as hard rules that must never be broken. Treat **Avoid** as strong preferences.
- **Not found:** copy `templates/profile.md` (in this skill's folder) to `family/profile.md`. Ask the user only the questions in that template, one short message, fill in their answers, and save it. Do not guess allergies: if the user doesn't answer that question, ask again before planning.

## 2. Draft the plan

Plan dinners for Monday to Sunday unless the user asks for other meals or days.

- Never use an ingredient listed under Allergies, including foods that contain it (see `reference/allergen-names.md`).
- Weeknight dinners (Mon–Thu) must fit **Weeknight cooking time**. Friday to Sunday may take longer.
- Reuse ingredients across meals to cut waste and cost (for example, a roast chicken on Sunday becomes Monday's wraps).
- No dinner repeats in the same week.
- Keep it kid-friendly if the profile lists children: one familiar dish or side in every dinner.

## 3. Write `plan.json`

Save the plan to `family/plan.json` in this exact shape:

```json
{
  "week_of": "2026-12-21",
  "days": [
    {
      "day": "Monday",
      "name": "Chicken & rice bowls",
      "prep_minutes": 30,
      "ingredients": ["chicken thighs", "rice", "carrots"]
    }
  ],
  "grocery_list": [
    {"item": "chicken thighs", "quantity": "2 lb", "aisle": "Meat & fish", "est_cost": 9.00}
  ]
}
```

Every ingredient must appear in `grocery_list` or under **Pantry staples** in the profile. Use realistic prices in the profile's currency.

## 4. Check it with the script (required)

Run:

```bash
python3 <skill-folder>/scripts/check_plan.py family/profile.md family/plan.json
```

The script checks allergies, avoided foods, the weekly budget, weeknight cooking time, repeated dinners and missing grocery items. If it prints any `FAIL` line, fix `plan.json` and run it again. Do not show the plan until it prints `ALL CHECKS PASSED`.

If a rule can't be met (for example, the budget is too low), tell the user which rule and why instead of breaking it quietly.

## 5. Show the result

Write `family/meal-plan.md` and show it to the user:

1. A table: day, dinner, cooking time.
2. The grocery list grouped by aisle, in the aisle order from `reference/aisles.md`, with quantities and the estimated total.
3. One line: "Checked against your family profile: no allergens, within budget."

## Safety rules

- This skill gives meal ideas, not medical or nutrition advice. For severe allergies, add: "Always check product labels for 'may contain' warnings."
- Only read and write files inside the user's `family/` folder. Do not read other files.
- Do not open websites, place orders or buy anything. If the user wants to order groceries, give them the list to paste into their store's app.
