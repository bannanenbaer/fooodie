# How it works

The meal plan, the learning and the barcode scanner in detail. How the parts fit together is described in
[ARCHITECTURE.md](ARCHITECTURE.md).

## Meal plan

[`plan.py`](../fooodie/plan.py): suggestions, voting, approving a plan made by hand, and an automatic plan with variety.

- Only the people in voters (HA users) may vote. The TV (“Kiosk”) only watches.
- One dish per day (lunch). An absolute majority (more than half in favour) decides.
- Without an absolute majority, lots are drawn among the suggestions with the most yes votes – as soon as everybody
  has voted or the day is tomorrow at the latest. Until then the provisional favourite is shown.
- A dish the majority is against (👎) drops out.
- Plan by hand: everyone else approves it as a whole or suggests something else for single days.
- Automatic plan: never meat two days in a row, never the same side twice in a row
  (potatoes, pasta, rice); recently eaten dishes come up less often.

## Learning

[`learning.py`](../fooodie/learning.py): the AI learns from rejections and changes to the plan.

Signals (per recipe and per feature such as kind of dish, meat/fish/vegetarian, side, effort, cost):
- The majority is against a suggestion (👎)              -> rejected (strongly negative)
- An AI suggestion loses against another dish             -> replaced (negative), the chosen dish -> chosen (positive)
  (vote, “Suggest something else”, admin “Fix”)
- An AI day is “taken out of the plan”                     -> removed (negative)
- An AI suggestion stays and is eaten                       -> accepted (slightly positive)
- “Why?” text with a change (“no meat”, “too elaborate”, “too expensive”, “again already” …) strengthens the matching feature.

Most signals are derived from the current state of the database on every planning run (if a vote changes,
what was learned changes with it). Only what would be lost when a day is deleted is saved beforehand in `learn_log`.
Older signals count less (half-life 90 days).

## Barcode scanner

[`scanner.py`](../fooodie/scanner.py): scan an empty package on the wall tablet – the product goes onto the shopping list
and one package out of the pantry.

Flow (HA automation on the event kiosk_barcode_scanned -> POST /api/shopping/barcode {code, source}):
1. Find the name: first our own products (scanned/checked in before), then Open Food Facts. What is found is remembered,
   so that it works without internet next time.
2. Onto the shopping list: as an ingredient from the catalogue (“Milch”), otherwise as the product name. If it is already on it, nothing twice.
   Unknown code: “Unknown item (EAN …)” – name it later in the app (Pantry).
3. Pantry: take out one package (same barcode, otherwise same ingredient), if there.

The same code within a few seconds counts only once (the camera sometimes detects twice).
