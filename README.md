# Triangle Day Builder

Plan it, share it, remember it. A date-night and girls'-night planner for Raleigh, Durham, Chapel Hill, Cary, Apex, Holly Springs and Fuquay-Varina.

## Run
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # add your TAVILY_API_KEY
bash start.sh                 # or: .venv/bin/python app.py  ->  http://localhost:8502
```
**No AI model is called.** Saved example plans are in `runs/`; open them from "Saved plans" without spending credits.

## How it works (Tavily + plain code)
1. **Tavily search** (basic, 1 credit each, page text included) for each stop type the mood needs: dinner, spa, class, market, events on that date, and so on. One more search pulls Reddit/TikTok posts for "What locals are saying".
2. **Reading the pages (`parse.py`)**: rules pull venue names (own sites and list articles), hours for the chosen weekday, street addresses and prices. Guide and news sites are read as lists, not as venues. Events must name the chosen date.
3. **Hours lookups**: for chosen stops with no hours, one small Tavily search each ("<venue> <town> NC hours"), then the day is re-planned with what was found.
4. **Planner (`agent.py`)**: tries every order of the stops and keeps the plan that fits opening hours, meal times, 15-minute travel gaps, the time window and the budget. The mood's core stops (e.g. relax = a meal and a spa) count more than extras. Stops left out say why.
5. **Map**: addresses become map points with OpenStreetMap (no key, business addresses only, cached).

A typical plan costs 5–9 Tavily credits; repeat runs come from `cache/` for free.

## Known limits
- Hours are often missing from venue pages; those stops say "Confirm hours" with the source link.
- Directory sites that look like a business (e.g. a pottery-class directory) can slip through as a venue.
- Lunch results in some towns come back as listing sites with no usable venues.
- Prices are estimates unless the page shows one.

## 2-minute demo
1. Open **Raleigh-date-relax-2026-12-18** from "Saved plans": dinner, then a foot massage, $150 of $150.
2. Point at the timeline, the map and "Where the money goes", then a "Confirm hours" label versus a checked one.
3. Open the **Behind the plan** tab: every venue considered, its score and source, and the Tavily credits used.
4. Build one live: Cary · Foodie · Free all day (about 10–20 s).
5. Finish on Text it / Email it and the **How was it?** tab.
