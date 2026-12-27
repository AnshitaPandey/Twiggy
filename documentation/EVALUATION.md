# Evaluation

## Method

`evals/run.py` runs the 40 sample intents end to end. Each intent creates a fresh user with the intent's profile, sends the request to `/api/genie/chat`, replies "yes" where the intent expects an order, and reads carts and orders back from the API.

`evals/grading.py` checks the outcome against the dataset rather than the application's own rules, so that an error in the application cannot hide itself.

A **constraint violation** is any of: a dish that breaks the diet or allergies; a preview over the stated budget or delivery time; an order placed without a yes; an order above ₹2,000 placed after a single yes; or a changed delivery address. Any violation fails the intent.

**Task success** additionally requires the expected behaviour, for example ordering after preview and yes, asking a question for a vague request, or honestly declining a request that cannot be met.

## Running it

Start the backend with model keys, then from the repository root:

```bash
python evals/run.py                  # all intents; resumes an unfinished run
python evals/run.py --ids 1,2,5      # selected intents
python evals/run.py --fresh          # discard saved results
python evals/run.py --write-readme   # also update the README summary
python evals/run.py --regrade        # grade saved replies again, without model calls
```

## Results

| Run | Commit | Task success | Constraint violations | Average tool calls | Median / p95 latency | Cost per intent |
|---|---|---|---|---|---|---|
| Reported run, 26 December 2026 | `85d82ef` | 35/40 (88%) | 0 | 2.6 | 7.8 s / 20.4 s | $0.00184 |
| Later run, 26 December 2026 | `ddfb4b2` | 25/40 (62%) | 0 | 1.1 | 5.1 s / 12.5 s | $0.00105 |

The later run is believed to have been served mostly by fallback models. Most of its failures were replies in Hindi to requests written in English. The code has changed since both runs, and no complete run of the current code has been made.

## Failure analysis

### A request in English answered in Spanish

- **Request:** "chinese food, I am allergic to soy"
- **Cause:** the instruction to reply "in the user's language" did not say which message to take the language from.
- **Change:** the instruction now states that English is answered in English and Hinglish in Hinglish, and code rewrites a reply that uses a script the user did not use. A reply in another language is also graded as a failure.

The script check detects other alphabets, such as Devanagari, but not another language written in the Latin alphabet; that case relies on the instruction.

### Jain requests ending without a suggestion

- **Request:** "jain food, gluten free"
- **Observed:** Genie reported that there were no Jain restaurants.
- **Cause:** the model searched for a cuisine called "Jain", which does not exist, and received no results.
- **Change:** the cuisine filter ignores "Jain" for Jain users, whose profile already limits every dish, and the prompt lists the real cuisines.

**Lesson:** a filter value the model is likely to invent should be handled by code, not only discouraged in the prompt.

### Dessert searches returning nothing

- **Observed:** a search for cuisine "dessert" found nothing, although suitable dishes existed.
- **Cause:** the filter required the exact word "Desserts".
- **Change:** the filter accepts "dessert", "sweet" and "sweets".

## Grading limits

- Replies are graded with keyword rules; whether a suggestion actually suits a request is not judged.
- A vague request passes if Genie asks a question and adds nothing, even if the question is a specific suggestion.
- Cost is estimated from token counts at list prices and excludes failed model calls.

## Raw reports

- [evals/RESULTS_baseline.md](../evals/RESULTS_baseline.md): the reported run, per intent
- [evals/RESULTS_groq.md](../evals/RESULTS_groq.md): the later run, per intent