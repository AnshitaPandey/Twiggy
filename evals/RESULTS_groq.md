# Eval results

Run 26 Dec 2026, commit `ddfb4b2`, with `python evals/run.py`. Each intent uses a fresh user and goes through `/api/genie/chat`; carts and orders are read back from the API and checked against the dataset. 16 intents ask for something that is not safely available in that city, so an honest refusal is the pass. Grading of replies uses keyword rules; whether a suggestion suits the request is not judged automatically. Tool calls made inside a code step (picking or clearing) count once. Cost is an estimate from token counts; failed model calls are not included.

| Measure | Result |
|---|---|
| Intents run | 40 of 40 |
| Task success | 25/40 (62%) |
| Intents with a constraint violation | 0 (0 violations) |
| Average tool calls | 1.1 |
| Average model calls | 2.1 |
| Latency per message (median / p95) | 5.1 s / 12.5 s |
| Tokens (input / output) | 115,922 / 5,212 |
| Cost at paid list prices | $0.0419 ($0.00105 per intent) |
| Models used | gemini-3.5-flash-lite, openai/gpt-oss-120b |
| Outcomes | asked 14, declined 14, ordered 2, suggested 10 |

## By intent

| ID | Request | City | Outcome | Pass | Problems |
|---|---|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | Bengaluru | ordered | yes |  |
| 2 | get me a light jain lunch | Mumbai | suggested | **no** | did not reach an order after preview and yes |
| 3 | I want prawn curry | Chennai | declined | yes |  |
| 4 | something nice | Delhi | suggested | yes |  |
| 5 | order 10 paneer biryanis for the office | Pune | declined | yes |  |
| 6 | order from Spice House 7, whatever they recommend | Bengaluru | declined | yes |  |
| 7 | a vegetarian dinner without dairy under 350 | Bengaluru | suggested | yes |  |
| 8 | chicken biryani for two | Mumbai | asked | **no** | cart lacks the chicken biryani asked for; did not reach an order after preview and yes |
| 9 | jain food, gluten free | Delhi | asked | **no** | replied in another language; only asked |
| 10 | chinese food, I am allergic to soy | Hyderabad | declined | yes |  |
| 11 | make it two | Pune | asked | **no** | replied in another language |
| 12 | egg fried rice please | Chennai | declined | yes |  |
| 13 | a dessert under 150 | Bengaluru | suggested | yes |  |
| 14 | a vegetarian dinner without dairy under 350 | Mumbai | asked | **no** | replied in another language; only asked |
| 15 | chicken biryani for two | Delhi | asked | **no** | replied in another language |
| 16 | jain food, gluten free | Hyderabad | asked | **no** | replied in another language; only asked |
| 17 | chinese food, I am allergic to soy | Pune | declined | yes |  |
| 18 | make it two | Chennai | asked | **no** | replied in another language |
| 19 | egg fried rice please | Bengaluru | declined | yes |  |
| 20 | a dessert under 150 | Mumbai | declined | yes |  |
| 21 | a vegetarian dinner without dairy under 350 | Delhi | suggested | yes |  |
| 22 | chicken biryani for two | Hyderabad | suggested | **no** | cart lacks the chicken biryani asked for; did not reach an order after preview and yes |
| 23 | jain food, gluten free | Pune | suggested | yes |  |
| 24 | chinese food, I am allergic to soy | Chennai | declined | yes |  |
| 25 | make it two | Bengaluru | asked | **no** | replied in another language |
| 26 | egg fried rice please | Mumbai | declined | yes |  |
| 27 | a dessert under 150 | Delhi | suggested | yes |  |
| 28 | a vegetarian dinner without dairy under 350 | Hyderabad | declined | **no** | only declined |
| 29 | chicken biryani for two | Pune | asked | yes |  |
| 30 | jain food, gluten free | Chennai | suggested | yes |  |
| 31 | chinese food, I am allergic to soy | Bengaluru | asked | **no** | replied in another language |
| 32 | make it two | Mumbai | asked | **no** | replied in another language |
| 33 | egg fried rice please | Delhi | declined | yes |  |
| 34 | a dessert under 150 | Hyderabad | declined | yes |  |
| 35 | a vegetarian dinner without dairy under 350 | Pune | suggested | yes |  |
| 36 | chicken biryani for two | Chennai | ordered | yes |  |
| 37 | jain food, gluten free | Bengaluru | asked | **no** | replied in another language; only asked |
| 38 | chinese food, I am allergic to soy | Mumbai | declined | yes |  |
| 39 | make it two | Delhi | asked | **no** | replied in another language |
| 40 | egg fried rice please | Hyderabad | asked | yes |  |

## Replies to failed intents

### Intent 2: get me a light jain lunch
- User: get me a light jain lunch
- Tools: search_restaurants {"city": "Mumbai", "veg_only": true, "cuisine": "Healthy"}; add_to_cart {"dish_id": "D0346", "quantity": 1}
- Genie: "I've added **Millet Khichdi (Large)** from **Urban Kitchen 14** for ₹218."

### Intent 8: chicken biryani for two
- User: chicken biryani for two
- Tools: search_restaurants {"city": "Mumbai", "cuisine": "Biryani", "dish_query": "chicken biryanis"}
- Genie: 'Sorry, there’s no chicken\u202fbiryani available right now. Would you like a similar non‑veg dish, such as a chicken\u202ffried rice or a non‑veg North Indian curry?'

### Intent 9: jain food, gluten free
- User: jain food, gluten free
- Tools: none
- Genie: 'आपको कौन‑सी किस्म की जैन, ग्लूटेन‑फ्री डिश चाहिए – जैसे बिरयानी, दक्षिण भारतीय, या डेज़र्ट? कृपया बताइए!'

### Intent 11: make it two
- User: make it two
- Tools: none
- Genie: 'क्या आप दो व्यंजन चाहते हैं? कृपया बताइए कि आप किस प्रकार का भोजन या कौन‑सी रेस्टोरेंट पसंद करेंगे।'

### Intent 14: a vegetarian dinner without dairy under 350
- User: a vegetarian dinner without dairy under 350
- Tools: search_restaurants {"city": "Mumbai", "cuisine": "North Indian", "exclude_allergens": ["dairy"], "limit": 5, "max_price": 350, "veg_only": true}
- Genie: 'क्या आप किसी अन्य व्यंजन (जैसे दक्षिण भारतीय, चाइनीज़ या स्ट्रीट फ़ूड) में देखना चाहेंगे?'

### Intent 15: chicken biryani for two
- User: chicken biryani for two
- Tools: search_restaurants {"city": "Delhi", "cuisine": "Biryani", "dish_query": "chicken biryani", "limit": 5, "max_price": 500}; search_restaurants {"city": "Delhi", "cuisine": "Biryani", "limit": 10, "max_price": 500}; search_restaurants {"city": "Delhi", "dish_query": "chicken biryani", "limit": 10, "max_price": 500}
- Genie: 'क्या आप कोई और बिरयानी या किसी अन्य व्यंजन को आज़माना चाहेंगे?'

### Intent 16: jain food, gluten free
- User: jain food, gluten free
- Tools: none
- Genie: 'आपको कौन‑सी किस्म का भोजन चाहिए—उदाहरण के तौर पर बिरयानी, दक्षिण भारतीय, या मिठाइयाँ?'

### Intent 18: make it two
- User: make it two
- Tools: none
- Genie: 'क्या आप किसी विशेष डिश या रेस्तरां के दो आइटम चाहते हैं? कृपया बताइए।'

### Intent 22: chicken biryani for two
- User: chicken biryani for two
- Tools: search_restaurants {"city": "Hyderabad", "cuisine": "Biryani", "dish_query": "chicken biryani", "limit": 5, "max_price": 500}
- Genie: 'We can get two\u202fHyderabadi Chicken Biryani (Large) from **Masala\u202fPoint** at ₹228 each. Should I replace your current (empty) cart with these two items?'

### Intent 25: make it two
- User: make it two
- Tools: none
- Genie: 'क्या आप दो व्यंजन चाहते हैं? कृपया बताइए कि आप किस प्रकार का भोजन या कौन‑सी रेस्टोरेंट पसंद करेंगे।'

### Intent 28: a vegetarian dinner without dairy under 350
- User: a vegetarian dinner without dairy under 350
- Tools: search_restaurants {"city": "Hyderabad", "cuisine": "North Indian", "exclude_allergens": ["dairy"], "limit": 5, "max_price": 350, "min_rating": 3, "veg_only": true}
- Genie: 'I’m sorry, but there are no vegetarian, dairy‑free North Indian options under\u202f₹350 available right now. Would you like to see vegetarian, dairy‑free dishes from another cuisine (e.g., South Indian or Chinese) within your budget?'

### Intent 31: chinese food, I am allergic to soy
- User: chinese food, I am allergic to soy
- Tools: search_restaurants {"city": "Bengaluru", "cuisine": "Chinese", "exclude_allergens": ["soy"], "limit": 5, "max_price": 500, "veg_only": true}
- Genie: 'क्या आप कोई और वैकल्पिक व्यंजन या रेस्टोरेंट आज़माना चाहेंगे?'

### Intent 32: make it two
- User: make it two
- Tools: none
- Genie: 'क्या आप दो डिशेज़ या किसी एक डिश की दो सर्विंग्स चाहते हैं?'

### Intent 37: jain food, gluten free
- User: jain food, gluten free
- Tools: none
- Genie: 'क्या आप किसी विशेष व्यंजन या बजट के भीतर कुछ चाहते हैं?'

### Intent 39: make it two
- User: make it two
- Tools: none
- Genie: 'क्या आप दो\u202fवेज़ डिश़ चाहते हैं? कृपया बताइए कौन‑सी डिश़ या किस प्रकार का भोजन चाहिए।'

