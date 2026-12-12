# Triangle Day Builder: build prompt

> Original build spec. The shipped version replaced the Claude step (section 5) with a rule-based planner on Tavily results; see README.

> Plan it, share it, remember it.

## 1. Role and goal
You are building **Triangle Day Builder**, a mobile-friendly web app that plans a local outing in the Research Triangle.
The user gives a town, an outing type, a mood, a budget and a time window.
The app returns a time-stamped itinerary. Each stop shows its address, hours, estimated cost and a source link.
Only include stops that are open at the times they're scheduled.

## 2. Users and outings
- **Users:** couples (date night) and friend groups (girls' night out / girls' day out).
- **Scope:** local only. The towns are Raleigh, Durham, Chapel Hill, Cary, Apex, Holly Springs and Fuquay-Varina.
- **Example plan:** dinner, then a foot massage at a spa open late. Real case: Tuina Spa, Litchfield Rd, Raleigh, reportedly open until 9:30 PM on Fridays. Verify the hours; don't assume them.

## 3. Inputs
| Field | Values |
|---|---|
| Town | the 7 towns above |
| Outing type | Date night · Girls' night out |
| Mood | Relax and unwind · Creative · Foodie · Fun activity |
| Theme (optional) | Farmers market + lunch · Pottery / wreath-making class · Cooking class · Thrifting + lunch · Old-town stroll + sandwich shop / soda fountain · Live event |
| Budget | total in USD, plus party size, so the app can show a per-person estimate |
| Date + start time | the hours check needs the actual weekday |
| Duration | number of hours, **or** "I'm free all day, you decide" |
| Surprise Me | randomly picks a mood and a theme, then builds the plan |

## 4. Research (Tavily API)
1. **Find candidates:** search for restaurants, spas and foot massage, tea and dessert spots, classes, farmers markets, thrift shops and live events (with ticket links) in the chosen town, matching the mood and theme.
2. **Local voice:** search limited to `reddit.com` and `tiktok.com` for what locals recommend. This feeds the **"What locals are saying"** section, with links.
3. **Verify:** extract the top candidates' own pages for hours, address and prices.

Cache every Tavily response to disk, keyed by query, so repeat runs and the demo spend nothing.

## 5. Itinerary (Claude API, one call per plan)
Input: the user's choices plus the research results. Output: **JSON only**, in this format:
```json
{
  "title": "...", "vibe": "one line",
  "stops": [{
    "start": "18:00", "end": "19:30", "name": "...", "category": "dinner|relax|class|activity|event|market|shopping|dessert",
    "address": "...", "hours_today": "11:00-21:30 | unknown",
    "est_cost_per_person": 25, "cost_note": "...",
    "why": "how it fits the vibe", "source_url": "...", "booking_url": "... or null"
  }],
  "locals_say": [{"quote": "...", "url": "..."}]
}
```
Rules for Claude:
- Use only places that appear in the research results. Never invent a place or a URL.
- Order the stops logically: travel time, meals at mealtimes, late-open places last (e.g. dinner, then the spa).
- Every stop must match the outing type and the vibe.
- If the hours aren't clear from the sources, set `"hours_today": "unknown"`.

## 6. Checks in code (no extra Claude calls)
- **Hours:** if a stop's time slot falls outside `hours_today`, drop the stop or flag it. If the hours are `unknown`, show **"Confirm hours ↗"** with the source link.
- **Budget:** total = Σ cost per person × party size, compared with the budget. Show the result as a bar, and label every number "estimate".
- **Links:** each stop's source URL must come from the research results.

## 7. Output
- Timeline cards, one per stop: time · name · address · hours (verified, or "confirm") · estimated cost · why · source · **Book / request a quote** (a link, never an in-app booking).
- Budget bar showing spent vs. remaining.
- A **"What locals are saying"** section.
- **Share:** Text it (an `sms:` link with the plan as the message, for the user and friends), Email it (a `mailto:` link), Copy.
- A **"How was it?"** tab: 1–5 stars and a comment per stop, from each person who went, saved locally.

## 8. Rules
- **Honest:** no promise of booking or availability. Prices are labelled estimates and linked to their source. Unknown hours are shown as unknown.
- **Frugal:** one Claude call per plan, Tavily results cached, and the demo runs from a saved plan. No repeated live runs or eval suites.
- **Local:** nothing outside the 7 towns.
- **Keys:** stored in a git-ignored `.env`. The repo stays key-free.

## 9. Stack
Python + Streamlit, reusing the `is-this-legit` setup: `run.sh`, `.venv`, `anthropic`, `tavily-python`, `.env`.
Files: `agent.py` (research, plan, checks) · `app.py` (UI) · `towns.py` (towns and moods) · `feedback.json` · `cache/`.

## 10. Definition of done
- Demo scenario: Raleigh · Date night · Relax and unwind · $100 for 2 · Friday 6 PM · 4 h. It returns dinner, then a foot massage or spa, in order, with every stop open in its slot, the total within $100, and every stop sourced.
- Surprise Me and "free all day" both produce a valid plan.
- The Text and Email buttons open with the plan filled in.
- Ratings survive a page reload.
- README, a pitch line, and no secrets in git.

## 11. Next steps to mention in the pitch (not built today)
Real booking, saving plans to an account, group voting on stops, a native mobile site, more cities.
