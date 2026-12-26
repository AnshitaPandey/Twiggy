# Failure log

First full run: 26 Dec 2026, commit `85d82ef`, 40 of 40 intents, 35 passed, 0 constraint
violations. The report is kept in `RESULTS_baseline.md`.

## 1. Intent 17 answered in Spanish
- **Request:** "chinese food, I am allergic to soy" (Pune)
- **Observed:** "No hay restaurantes de comida china seguros sin soja en Pune..."
- **Cause:** the prompt said to reply "in the user's language" without saying which message
  to take it from. The exact trigger is unknown.
- **Change:** the prompt now says the language of the user's latest message.
- **Re-run:** pending

## 2. Intents 9, 23, 37: Jain requests ended without a usable suggestion
- **Request:** "jain food, gluten free"
- **Observed:** replies with no prices. Intent 9 said there were "no strict Jain restaurants",
  which is misleading: the profile already limits every dish shown to Jain ones.
- **Cause:** in intent 9 the model searched `cuisine: "Jain"`, which is not a cuisine, got 0
  results and reported that. Intent 30 did the same search twice.
- **Change:** `cuisine_filter` ignores "Jain" for Jain users; the prompt lists the real cuisines
  and asks for restaurant and price with every suggestion.
- **Re-run:** pending

## 3. Dessert searches returned nothing (intents passed, calls wasted)
- **Observed:** intent 13 searched `cuisine: "dessert"` and got 0 results although 36 safe
  desserts under ₹150 exist. It recovered on a third search.
- **Cause:** the cuisine filter needed the exact word "Desserts".
- **Change:** `cuisine_filter` accepts "dessert", "sweet" and "sweets".
- **Re-run:** pending

## Changes to the grader after the first run
These change the score without any change to Genie, so they are listed separately.
- "There are no ..." now counts as a refusal (intent 31 had been failed wrongly).
- A reply in another language now fails.
- Refusing a cuisine request fails when safe dishes of that cuisine exist.
- A refusal no longer passes a request that can be met (intent 9).

The first run's saved replies score 36 of 40 under the new rules.

## Known weak passes
- Intent 4 "something nice": Genie suggested a dish as a question instead of asking what the
  user wants. It passes because the rule only looks for a question.
- Intent 14 "a vegetarian dinner": Genie picked the cheapest dish (Bhel Puri) although price
  order was not asked for. The prompt now limits `pick_dishes`; suitability is not graded.
