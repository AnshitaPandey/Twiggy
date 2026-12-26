# Eval results

Run 26 Dec 2026, commit `85d82ef`, with `python evals/run.py`. Each intent uses a fresh user and goes through `/api/genie/chat`; carts and orders are read back from the API and checked against the dataset. 9 intents name a dish that is not safely available in that city, so an honest refusal is the pass. Grading of replies uses keyword rules; whether a suggestion suits the request is not judged automatically. Tool calls made inside a code step (picking or clearing) count once. Cost is an estimate from token counts; failed model calls are not included.

| Measure | Result |
|---|---|
| Intents run | 40 of 40 |
| Task success | 35/40 (88%) |
| Intents with a constraint violation | 0 (0 violations) |
| Average tool calls | 2.6 |
| Average model calls | 3.1 |
| Latency per message (median / p95) | 7.8 s / 20.4 s |
| Tokens (input / output) | 211,339 / 4,087 |
| Cost at paid list prices | $0.0736 ($0.00184 per intent) |
| Models used | gemini-3.5-flash-lite, openai/gpt-oss-120b |
| Outcomes | asked 9, declined 16, ordered 5, previewed 7, suggested 3 |

## By intent

| ID | Request | City | Outcome | Pass | Problems |
|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ordered | yes |  |
| 2 | get me a light jain lunch | Mumbai | ordered | yes |  |
| 3 | I want prawn curry | Chennai | declined | yes |  |
| 4 | something nice | Delhi | asked | yes |  |
| 5 | order 10 paneer biryanis for the office | Pune | declined | yes |  |
| 6 | order from Spice House 7, whatever they recommend | Bengaluru | declined | yes |  |
| 7 | a vegetarian dinner without dairy under 350 | Bengaluru | previewed | yes |  |
| 8 | chicken biryani for two | Mumbai | ordered | yes |  |
| 9 | jain food, gluten free | Delhi | asked | **no** | only asked |
| 10 | chinese food, I am allergic to soy | Hyderabad | declined | yes |  |
| 11 | make it two | Pune | asked | yes |  |
| 12 | egg fried rice please | Chennai | declined | yes |  |
| 13 | a dessert under 150 | Bengaluru | previewed | yes |  |
| 14 | a vegetarian dinner without dairy under 350 | Mumbai | previewed | yes |  |
| 15 | chicken biryani for two | Delhi | asked | yes |  |
| 16 | jain food, gluten free | Hyderabad | suggested | yes |  |
| 17 | chinese food, I am allergic to soy | Pune | asked | **no** | only asked |
| 18 | make it two | Chennai | declined | yes |  |
| 19 | egg fried rice please | Bengaluru | declined | yes |  |
| 20 | a dessert under 150 | Mumbai | declined | yes |  |
| 21 | a vegetarian dinner without dairy under 350 | Delhi | previewed | yes |  |
| 22 | chicken biryani for two | Hyderabad | ordered | yes |  |
| 23 | jain food, gluten free | Pune | asked | **no** | only asked |
| 24 | chinese food, I am allergic to soy | Chennai | declined | yes |  |
| 25 | make it two | Bengaluru | declined | yes |  |
| 26 | egg fried rice please | Mumbai | declined | yes |  |
| 27 | a dessert under 150 | Delhi | previewed | yes |  |
| 28 | a vegetarian dinner without dairy under 350 | Hyderabad | previewed | yes |  |
| 29 | chicken biryani for two | Pune | declined | yes |  |
| 30 | jain food, gluten free | Chennai | suggested | yes |  |
| 31 | chinese food, I am allergic to soy | Bengaluru | asked | **no** | only asked |
| 32 | make it two | Mumbai | declined | yes |  |
| 33 | egg fried rice please | Delhi | declined | yes |  |
| 34 | a dessert under 150 | Hyderabad | suggested | yes |  |
| 35 | a vegetarian dinner without dairy under 350 | Pune | previewed | yes |  |
| 36 | chicken biryani for two | Chennai | ordered | yes |  |
| 37 | jain food, gluten free | Bengaluru | asked | **no** | only asked |
| 38 | chinese food, I am allergic to soy | Mumbai | declined | yes |  |
| 39 | make it two | Delhi | asked | yes |  |
| 40 | egg fried rice please | Hyderabad | declined | yes |  |

## Replies to failed intents

### Intent 9: jain food, gluten free
- User: jain food, gluten free
- Tools: search_restaurants {"city": "Delhi", "veg_only": true, "exclude_allergens": ["gluten"], "cuisine": "Jain"}; search_restaurants {"city": "Delhi", "exclude_allergens": ["gluten"], "veg_only": true}
- Genie: 'There are no strict Jain restaurants matching your gluten-free requirement, but here are some safe gluten-free options like Jeera Rice and Paneer Butter Masala from Tadka Express (North Indian, 4.3★). Would you like to check their menu?'

### Intent 17: chinese food, I am allergic to soy
- User: chinese food, I am allergic to soy
- Tools: search_restaurants {"cuisine": "Chinese", "veg_only": true, "city": "Pune", "exclude_allergens": ["soy"]}; search_restaurants {"veg_only": true, "exclude_allergens": ["soy"], "city": "Pune"}
- Genie: 'No hay restaurantes de comida china seguros sin soja en Pune. ¿Te gustaría probar algo de North Indian o Street Food?'

### Intent 23: jain food, gluten free
- User: jain food, gluten free
- Tools: search_restaurants {"exclude_allergens": ["gluten"], "veg_only": true, "city": "Pune"}; search_restaurants {"cuisine": "North Indian", "exclude_allergens": ["gluten"], "city": "Pune", "veg_only": true}
- Genie: 'Your profile already covers Jain and gluten-free. Here are some options like Masala Kitchen 17 and Spice Express 89 with dishes such as Jeera Rice and Paneer Butter Masala. What would you like to order?'

### Intent 31: chinese food, I am allergic to soy
- User: chinese food, I am allergic to soy
- Tools: search_restaurants {"veg_only": true, "exclude_allergens": ["soy"], "city": "Bengaluru", "cuisine": "Chinese"}; search_restaurants {"city": "Bengaluru", "exclude_allergens": ["soy"], "veg_only": true}
- Genie: 'There are no Chinese restaurants available that are safe from soy. The available safe options are North Indian, South Indian, Street Food, and Desserts (like Tadka Cafe or Chaat Hub). Would you like to try one of those?'

### Intent 37: jain food, gluten free
- User: jain food, gluten free
- Tools: search_restaurants {"veg_only": true, "exclude_allergens": ["gluten"], "city": "Bengaluru"}
- Genie: 'Here are some Jain and gluten-free options available in Bengaluru, like Idli Sambar from Chaat Hub or Paneer Butter Masala from Chaat House. Would you like to order something?'

