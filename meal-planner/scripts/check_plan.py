#!/usr/bin/env python3
"""Check a meal plan against a family profile.

Usage: python3 check_plan.py family/profile.md family/plan.json

Standard library only. Reads the two files it is given and nothing else.
No network access. Exit code 0 = all checks passed, 1 = at least one failed.
"""

import json
import re
import sys

# Keep in sync with reference/allergen-names.md
ALLERGENS = {
    "peanuts": ["peanut", "peanut butter", "peanut oil", "satay"],
    "tree nuts": ["almond", "cashew", "walnut", "pecan", "pistachio", "hazelnut",
                  "macadamia", "pine nut", "pesto", "nut butter", "almond milk"],
    "dairy": ["milk", "cheese", "butter", "yogurt", "yoghurt", "cream", "sour cream",
              "ghee", "parmesan", "mozzarella", "cheddar", "feta", "whey"],
    "eggs": ["egg", "mayonnaise", "mayo", "aioli", "egg noodles"],
    "gluten": ["wheat", "flour", "bread", "pasta", "spaghetti", "couscous", "tortilla",
               "pita", "breadcrumbs", "soy sauce", "noodles", "barley"],
    "soy": ["soy", "soy sauce", "tofu", "edamame", "tempeh", "miso"],
    "fish": ["salmon", "tuna", "cod", "tilapia", "anchovy", "fish sauce"],
    "shellfish": ["shrimp", "prawn", "crab", "lobster", "scallop", "mussel", "clam"],
    "sesame": ["sesame", "sesame oil", "tahini", "hummus"],
}

# Phrases that contain an allergen word but are safe for that allergy.
SAFE_PHRASES = {
    "dairy": ["coconut milk", "oat milk", "almond milk", "soy milk", "rice milk",
              "peanut butter", "nut butter", "almond butter", "cocoa butter",
              "dairy-free", "cream of tartar"],
    "gluten": ["gluten-free", "rice noodles", "corn tortilla", "rice paper"],
    "eggs": ["egg-free", "eggless", "vegan mayo"],
}

ALIASES = {"peanut": "peanuts", "tree nut": "tree nuts", "nuts": "tree nuts",
           "milk": "dairy", "lactose": "dairy", "egg": "eggs", "wheat": "gluten",
           "shellfish": "shellfish", "seafood": "shellfish"}


def read_sections(path):
    """Return {section heading (lowercase): [bullet lines]} from a markdown file."""
    sections, current = {}, None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("## "):
                current = line[3:].strip().lower()
                sections[current] = []
            elif current and line.startswith("- "):
                sections[current].append(line[2:].strip())
    return sections


def number_in(lines, label):
    for line in lines:
        if label in line.lower():
            match = re.search(r"(\d+(?:\.\d+)?)", line)
            if match:
                return float(match.group(1))
    return None


def as_list(lines):
    items = [l.lower() for l in lines if l.lower() not in ("none", "n/a", "")]
    return items


def mentions(text, word):
    """Whole-word match that also accepts a trailing s/es (nut -> nuts)."""
    return re.search(r"\b" + re.escape(word) + r"(e?s)?\b", text) is not None


def hits_allergy(text, allergy):
    key = ALIASES.get(allergy, allergy)
    words = ALLERGENS.get(key, []) + [allergy.rstrip("s")]
    for safe in SAFE_PHRASES.get(key, []):
        text = text.replace(safe, " ")
    return sorted({w for w in words if mentions(text, w)})


def main(profile_path, plan_path):
    profile = read_sections(profile_path)
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)

    allergies = as_list(profile.get("allergies", []))
    avoid = as_list(profile.get("avoid", []))
    pantry = as_list(profile.get("pantry staples", []))
    budget = number_in(profile.get("budget", []), "budget")
    max_minutes = number_in(profile.get("cooking time", []), "weeknight")

    days = plan.get("days", [])
    grocery = plan.get("grocery_list", [])
    grocery_names = [g["item"].lower() for g in grocery]
    failures, passes = [], []

    # 1. Allergies (hard rule) and avoided foods, in every meal and grocery item
    things = [(f'{d["day"]}: {d["name"]}', " ; ".join([d["name"]] + d["ingredients"]).lower())
              for d in days]
    things += [(f'grocery item "{g["item"]}"', g["item"].lower()) for g in grocery]
    for allergy in allergies:
        for where, text in things:
            found = hits_allergy(text, allergy)
            if found:
                failures.append(f"ALLERGY ({allergy}) in {where}: {', '.join(found)}")
    for food in avoid:
        for where, text in things:
            if mentions(text, food.rstrip("s")):
                failures.append(f"AVOIDED FOOD ({food}) in {where}")
    if allergies and not any(f.startswith("ALLERGY") for f in failures):
        passes.append(f"No allergens ({', '.join(allergies)}) in any meal or grocery item")
    if avoid and not any(f.startswith("AVOIDED") for f in failures):
        passes.append(f"No avoided foods ({', '.join(avoid)})")

    # 2. Budget
    total = sum(float(g.get("est_cost", 0)) for g in grocery)
    if budget is not None:
        if total > budget:
            failures.append(f"BUDGET: estimated {total:.2f} is over the {budget:.2f} limit")
        else:
            passes.append(f"Grocery estimate {total:.2f} is within the {budget:.2f} budget")

    # 3. Weeknight cooking time (Mon-Thu)
    if max_minutes is not None:
        slow = [d for d in days if d["day"].lower() in ("monday", "tuesday", "wednesday", "thursday")
                and d.get("prep_minutes", 0) > max_minutes]
        for d in slow:
            failures.append(f'TIME: {d["day"]} takes {d["prep_minutes"]} min (limit {max_minutes:.0f})')
        if not slow:
            passes.append(f"All weeknight dinners take {max_minutes:.0f} minutes or less")

    # 4. No repeated dinners
    names = [d["name"].strip().lower() for d in days]
    repeats = sorted({n for n in names if names.count(n) > 1})
    if repeats:
        failures.append(f"REPEAT: {', '.join(repeats)} appears more than once")
    else:
        passes.append(f"{len(days)} different dinners, no repeats")

    # 5. Every ingredient is on the grocery list or in the pantry
    have = grocery_names + pantry
    missing = sorted({i for d in days for i in d["ingredients"]
                      if not any(i.lower() in h or h in i.lower() for h in have)})
    if missing:
        failures.append(f"MISSING from grocery list: {', '.join(missing)}")
    else:
        passes.append("Every ingredient is on the grocery list or in the pantry")

    for p in passes:
        print(f"PASS  {p}")
    for f in failures:
        print(f"FAIL  {f}")
    print("ALL CHECKS PASSED" if not failures else f"{len(failures)} CHECK(S) FAILED")
    return 0 if not failures else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
