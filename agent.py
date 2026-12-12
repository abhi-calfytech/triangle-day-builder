"""Triangle Day Builder: plans a date night or girls' night out in a Research Triangle town.

Tavily only. Tavily search (with page text) finds venues, events and local posts. Plain code
reads hours, addresses and prices from that text, then schedules the day: opening hours, meal
times, travel gaps, the time window and the budget. No AI model is called.

Run:
  python agent.py --town Raleigh --outing date --mood relax --budget 150 --party 2 --date 2026-12-18 --start 18:00 --hours 4
  python agent.py ... --offline   # cached Tavily results only
"""
import argparse
import datetime as dt
import hashlib
import itertools
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

import parse as P

HERE = Path(__file__).parent
load_dotenv(HERE / ".env")
load_dotenv(HERE.parent / ".env")  # shared Build Day keys

TOWNS = ["Raleigh", "Durham", "Chapel Hill", "Cary", "Apex", "Holly Springs", "Fuquay-Varina"]
MOODS = {"relax": "Relax and unwind", "creative": "Creative", "foodie": "Foodie", "fun": "Fun activity"}
THEMES = ["", "Farmers market + lunch", "Pottery or wreath-making class", "Cooking class",
          "Thrifting + lunch", "Old-town stroll + sandwich shop or soda fountain", "Live event"]
CACHE = HERE / "cache"
RUNS = HERE / "runs"
TRAVEL = 15
PAGE_CHARS = 15000

# label, Material icon, minutes, typical $/person, allowed start window (earliest, latest)
CATS = {
    "dinner":   ("Dinner", "restaurant", 90, 35, (17 * 60, 20 * 60 + 30)),
    "lunch":    ("Lunch", "lunch_dining", 60, 16, (11 * 60, 14 * 60)),
    "relax":    ("Spa and foot massage", "spa", 60, 40, (9 * 60, 21 * 60)),
    "dessert":  ("Dessert and tea", "icecream", 45, 9, (12 * 60, 22 * 60 + 30)),
    "class":    ("Creative class", "palette", 120, 45, (9 * 60, 20 * 60)),
    "cooking":  ("Cooking class", "soup_kitchen", 150, 70, (10 * 60, 19 * 60 + 30)),
    "market":   ("Farmers market", "storefront", 75, 12, (7 * 60, 12 * 60)),
    "activity": ("Fun activity", "sports_esports", 90, 20, (10 * 60, 21 * 60)),
    "event":    ("Live event", "confirmation_number", 120, 25, (10 * 60, 21 * 60 + 30)),
    "shopping": ("Thrift and vintage", "shopping_bag", 90, 25, (10 * 60, 18 * 60)),
    "stroll":   ("Old-town stroll", "directions_walk", 60, 0, (9 * 60, 19 * 60)),
}
THEME_CATS = {"Farmers market + lunch": ["market", "lunch"], "Pottery or wreath-making class": ["class"],
              "Cooking class": ["cooking"], "Thrifting + lunch": ["shopping", "lunch"],
              "Old-town stroll + sandwich shop or soda fountain": ["stroll", "lunch"], "Live event": ["event"]}
ALL_DAY = {"relax": ["stroll", "lunch", "relax", "dinner", "dessert"],
           "creative": ["market", "lunch", "class", "dinner"],
           "foodie": ["market", "lunch", "cooking", "dessert"],
           "fun": ["shopping", "lunch", "activity", "dinner", "event"]}
WINDOW = {"relax": ["meal", "relax", "dessert"], "creative": ["class", "meal", "dessert"],
          "foodie": ["market", "meal", "cooking", "dessert"], "fun": ["activity", "meal", "event", "shopping"]}

COLORS = {"dinner": "#E4572E", "lunch": "#E09F1F", "relax": "#1FA39A", "dessert": "#D4568A", "class": "#7A5CFA",
          "cooking": "#C2702A", "market": "#4E9F45", "activity": "#2F80ED", "event": "#9B51E0", "shopping": "#A8763E",
          "stroll": "#5B7FA6"}

CORE = {"relax": {"meal", "lunch", "dinner", "relax"}, "creative": {"class", "meal", "lunch", "dinner"},
        "foodie": {"market", "cooking", "meal", "lunch", "dinner"}, "fun": {"activity", "meal", "lunch", "dinner"}}

STATS = {"searches": 0, "credits": 0, "cache_hits": 0}
OFFLINE = False


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def hhmm(m):
    m = int(m) % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


def mins(t):
    h, m = map(int, t.split(":"))
    return h * 60 + m


def fmt12(m):
    m = int(m) % (24 * 60)
    h, mm = divmod(m, 60)
    return f"{h % 12 or 12}:{mm:02d} {'PM' if h >= 12 else 'AM'}"


def host(url):
    return urlparse(url).netloc.lower().removeprefix("www.")


# ---------------------------------------------------------------- Tavily (cached)
_client = None


def tavily():
    global _client
    if _client is None:
        from tavily import TavilyClient
        _client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    return _client


def search(query, **kw):
    CACHE.mkdir(exist_ok=True)
    args = {"max_results": 8, "search_depth": "basic", "include_raw_content": "markdown", **kw}
    key = hashlib.sha256(json.dumps(["v2", query, args], sort_keys=True).encode()).hexdigest()[:20]
    path = CACHE / f"tsearch-{key}.json"
    if path.exists():
        STATS["cache_hits"] += 1
        return json.loads(path.read_text())
    if OFFLINE:
        log(f"  offline, not cached: {query}")
        return {"results": []}
    log(f"  Tavily search: {query}")
    out = tavily().search(query, include_usage=True, **args)
    STATS["searches"] += 1
    STATS["credits"] += (out.get("usage") or {}).get("credits", 1)
    for r in out.get("results", []):
        r["raw_content"] = (r.get("raw_content") or "")[:PAGE_CHARS]
    path.write_text(json.dumps(out))
    return out


# ---------------------------------------------------------------- research
def query_for(cat, town, outing, day):
    who = "date night" if outing == "date" else "girls night out"
    t = f"{town} NC"
    return {
        "dinner": f"{who} dinner restaurant {t}",
        "lunch": f"lunch cafe sandwich shop soda fountain {t}",
        "relax": f"foot massage spa {t} hours",
        "dessert": f"dessert or tea house open late {t}",
        "class": f"pottery wreath making craft workshop class {t}",
        "cooking": f"cooking class for couples {t}",
        "market": f"farmers market {t} hours",
        "activity": f"escape room bowling karaoke axe throwing mini golf {t}",
        "event": f"events in {t} on {day:%B %-d %Y}",
        "shopping": f"vintage thrift shops {t}",
        "stroll": f"historic downtown main street stroll {t}",
    }[cat]


def candidates_from(result, cat, town, day):
    """Turn one search result into venue candidates with facts read from its page text."""
    url, title = result["url"], result.get("title", "")
    raw = result.get("raw_content") or ""
    text = raw + "\n" + (result.get("content") or "")
    wd = day.weekday()

    def make(name, body, own, place=None):
        h = P.hours_for(body, wd)
        if h and h[2] == "closed":
            return None  # closed that day
        addr = P.address(body, town)
        pr = P.price(body)
        if pr and pr > 3 * max(CATS[cat][3], 10):
            pr = None  # a price far above the norm is usually something else on the page
        local = town.lower() in f"{addr} {place} {url} {name}".lower()
        other = bool(place) and any(t.lower() in place.lower() for t in TOWNS if t != town)
        ev = P.event_on(body, day) if cat in ("event", "class", "cooking") else None
        desc = re.sub(r"\s+", " ", result.get("content") or "") if own else re.sub(r"[#*\[\]()\s]+", " ", body)
        score = ((3 if own else 0) + (3 if h and h[2] == "verified" else 1 if h else 0) + (2 if addr else 0)
                 + (1 if pr else 0) + (2 if local else 0) - (3 if other else 0) + (2 if ev else 0))
        return {"name": name, "category": cat, "source_url": url, "own_site": own, "address": addr, "hours": h,
                "price": pr, "event": ev, "description": desc.strip()[:220], "score": score, "place": place}

    out = []
    single_event_page = any(a in url for a in ("eventbrite.com/e/", "corsizio.com/event"))
    if P.is_aggregator(url) and not single_event_page and cat != "event":
        return out
    event_page = single_event_page or re.search(r"/events?[-/]|event-detail|/e/", url) is not None
    if event_page and cat in ("event", "class", "cooking") and not P.is_listicle(title, url):
        if P.event_on(text, day):
            out.append(make(P.clean_title(title, url), text, P.own_site(title, url)))
        return [c for c in out if c]  # an event page for another date is skipped
    own = P.own_site(title, url)
    if own and (cat in ("class", "cooking") and not P.is_listicle(title, url) or not P.is_guide(title, url, raw)):
        out.append(make(P.clean_title(title, url), text, True))
    else:
        for v in P.venues_from_list(raw, town, limit=10):
            vn = P.venue_name(v["name"])
            if not vn:
                continue
            c = make(vn[0], v["text"], False, vn[1])
            evidence = c and (c["address"] or c["hours"] or c["price"] or raw.lower().count(vn[0].lower()) >= 2)
            if not evidence:
                continue  # a heading with nothing behind it is usually page furniture
            if cat == "event" and not c["event"]:
                continue  # an event must name the chosen date
            out.append(c)
    return [c for c in out if c]


def research(p, cats):
    day = dt.date.fromisoformat(p["date"])
    pool = {}
    for cat in dict.fromkeys(cats):
        kw = {"time_range": "month"} if cat == "event" else {}
        res = search(query_for(cat, p["town"], p["outing"], day), **kw)
        seen, found = set(), []
        for r in res.get("results", []):
            for c in candidates_from(r, cat, p["town"], day):
                k = re.sub(r"[^a-z0-9]", "", c["name"].lower())
                if k in seen or len(k) < 3:
                    continue
                seen.add(k)
                found.append(c)
        pool[cat] = sorted(found, key=lambda c: -c["score"])[:6]
        log(f"  {cat}: {len(pool[cat])} candidates")
    who = "date ideas" if p["outing"] == "date" else "girls night ideas"
    loc = search(f"{p['town']} NC {MOODS[p['mood']].lower()} {who}",
                 include_domains=["reddit.com", "tiktok.com"], include_raw_content=False)
    locals_ = [{"title": r.get("title", ""), "quote": re.sub(r"\s+", " ", r.get("content") or "")[:240], "url": r["url"]}
               for r in loc.get("results", []) if r.get("url")][:4]
    return pool, locals_


# ---------------------------------------------------------------- planner (no AI)
def slots_for(p):
    theme = THEME_CATS.get(p.get("theme") or "", [])
    base = ALL_DAY[p["mood"]] if p.get("all_day") else WINDOW[p["mood"]]
    out = []
    for c in theme + base:
        if c in out or (c == "meal" and ("lunch" in out or "dinner" in out)):
            continue
        out.append(c)
    return out


def place_stop(c, cat, cursor, end):
    """Earliest start for candidate c at or after cursor, or None if it can't fit."""
    dur, (lo, hi) = CATS[cat][2], CATS[cat][4]
    st = max(cursor, lo)
    if c.get("event") and c["event"][0] is not None:
        st = c["event"][0]
        if st < cursor:
            return None
    h = c.get("hours")
    if h and h[0] is not None:
        st = max(st, h[0])
        if st + dur > h[1]:
            return None
    if st > hi or st + dur > end or st - cursor > 150:
        return None
    return st


def schedule(order, pool, p, start, end):
    cursor, used, stops, total = start, set(), [], 0
    for slot in order:
        cat = ("lunch" if cursor < 15 * 60 else "dinner") if slot == "meal" else slot
        for c in pool.get(cat, []):  # best candidate first
            if c["name"] in used:
                continue
            st = place_stop(c, cat, cursor, end)
            cost = (c["price"] or CATS[cat][3]) * p["party"]
            if st is None or total + cost > p["budget"]:
                continue
            en = st + CATS[cat][2]
            used.add(c["name"])
            stops.append({**c, "category": cat, "st": st, "en": en, "cost": cost})
            total += cost
            cursor = en + TRAVEL
            break
    return stops, total


def plan_score(stops, start, core=frozenset()):
    if not stops:
        return -1e9
    gaps = [b["st"] - a["en"] for a, b in zip(stops, stops[1:])]
    return (sum(160 if s["category"] in core else 80 for s in stops) + sum(30 for s in stops if s["hours"] and s["hours"][2] == "verified")
            + sum(10 for s in stops if s["own_site"]) + sum(s["score"] for s in stops)
            - sum(max(0, g - TRAVEL) for g in gaps) / 3 - (stops[0]["st"] - start) / 6)


def make_plan(p, pool):
    start = mins("09:00" if p.get("all_day") else p["start"])
    end = mins("21:30") if p.get("all_day") else min(start + int(float(p["hours"]) * 60), 24 * 60 - 1)
    slots = slots_for(p)
    best, best_score = ([], 0), -1e18
    for order in itertools.permutations(slots):
        stops, total = schedule(order, pool, p, start, end)
        sc = plan_score(stops, start, CORE[p["mood"]] | set(THEME_CATS.get(p.get("theme") or "", [])))
        if sc > best_score:
            best, best_score = (stops, total), sc
    stops, total = best
    got = {s["category"] for s in stops}
    missing = []
    for s in slots:
        if s in got or (s == "meal" and got & {"lunch", "dinner"}):
            continue
        cats = ["lunch", "dinner"] if s == "meal" else [s]
        cands = [c for k in cats for c in pool.get(k, [])]
        label = "A meal" if s == "meal" else CATS[s][0]
        pairs = [(k, c) for k in cats for c in pool.get(k, [])]
        open_ = [(k, c) for k, c in pairs if place_stop(c, k, start, end) is not None]
        if not pairs:
            why_ = "nothing suitable came up in the search"
        elif not open_:
            ex = next((c for k, c in pairs if c.get("hours") and c["hours"][0] is not None), None)
            why_ = "nothing found is open during your time window" + (
                f" ({ex['name']} is open {fmt12(ex['hours'][0])} to {fmt12(ex['hours'][1])})" if ex else "")
        else:
            cheapest = min((c["price"] or CATS[k][3]) for k, c in open_)
            if total + cheapest * p["party"] > p["budget"]:
                why_ = f"with the other stops, even the cheapest option (about ${cheapest}/person) would go over your budget"
            else:
                why_ = "there was no time left after the other stops"
        missing.append({"label": label, "reason": why_, "options": [c["name"] for c in cands][:3]})
    return stops, total, missing, start, end


def why(s, weekday):
    bits = []
    h = s.get("hours")
    if h and h[2] == "verified":
        bits.append(f"Open {fmt12(h[0])} to {fmt12(h[1])} on {weekday}, per its page.")
    elif h:
        bits.append(f"Page lists {fmt12(h[0])} to {fmt12(h[1])} without naming the day, so confirm.")
    if s.get("event"):
        bits.append(f"Listed for this date: “{s['event'][1][:100]}”.")
    if s["category"] in ("dinner", "lunch"):
        bits.append(f"Placed at {s['category']} time.")
    if s["category"] in ("relax", "dessert") and h and h[1] >= 20 * 60:
        bits.append("Open late, so it works near the end of the night.")
    if not s["own_site"]:
        bits.append(f"Found in a local guide on {host(s['source_url'])}.")
    return " ".join(bits)


def enrich_hours(stops, pool, p, day, limit=3):
    """One small Tavily search per chosen stop without hours: '<name> <town> NC hours'."""
    n = 0
    for s in stops:
        if n >= limit or (s.get("hours") and s["hours"][2] == "verified"):
            continue
        res = search(f"{s['name']} {p['town']} NC hours", max_results=3, include_raw_content=False)
        n += 1
        key = s["name"].lower()[:20]
        for r in res.get("results", []):
            txt = f"{r.get('title', '')}\n{r.get('content', '')}"
            if key not in txt.lower():
                continue
            h = P.hours_for(r.get("content") or "", day.weekday())
            if h:
                for c in pool.get(s["category"], []):
                    if c["name"] == s["name"]:
                        c["hours"], c["hours_url"] = h, r["url"]
                        c["score"] += 3 if h[2] == "verified" else 1
                        if not c["address"]:
                            c["address"] = P.address(r.get("content") or "", p["town"])
                break
    return n


# ---------------------------------------------------------------- map points (OpenStreetMap, no key)
def geocode(q):
    """Address -> (lat, lon) via OpenStreetMap Nominatim, cached. Sends only the business address."""
    import time
    import urllib.parse
    import urllib.request
    path = CACHE / "geo.json"
    CACHE.mkdir(exist_ok=True)
    try:
        cache = json.loads(path.read_text())
    except Exception:
        cache = {}
    if q in cache:
        return cache[q]
    if OFFLINE:
        return None
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": q, "format": "json", "limit": 1, "countrycodes": "us"})
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "triangle-day-builder/1.0 (local demo)"})
        with urllib.request.urlopen(req, timeout=10) as r:
            js = json.loads(r.read())
        pt = [float(js[0]["lat"]), float(js[0]["lon"])] if js else None
    except Exception:
        pt = None
    cache[q] = pt
    path.write_text(json.dumps(cache))
    time.sleep(1.1)  # Nominatim asks for at most one request per second
    return pt


def add_points(stops, town):
    for s in stops:
        if not s.get("address"):
            continue
        addr = re.sub(r",?\s*(?:Suite|Ste\.?|Unit|#)\s*[\w-]+", "", s["address"])
        q = addr if re.search(r"\bNC\b|North Carolina", addr) else f"{addr}, {town}, NC"
        pt = geocode(q) or geocode(f"{s['name']}, {town}, NC")
        if pt and 35.3 < pt[0] < 36.3 and -79.3 < pt[1] < -78.3:  # inside the Triangle
            s["lat"], s["lon"] = pt


# ---------------------------------------------------------------- entry point
def build(p, offline=False):
    global OFFLINE
    OFFLINE = offline
    for k in STATS:
        STATS[k] = 0
    p = dict(p)
    day = dt.date.fromisoformat(p["date"])
    slots = slots_for(p)
    cats = [c for s in slots for c in (["lunch", "dinner"] if s == "meal" else [s])]
    log(f"Planning {p['outing']} / {p['mood']} in {p['town']} on {p['date']} · slots {slots}")
    pool, locals_ = research(p, cats)
    stops, total, missing, start, end = make_plan(p, pool)
    if enrich_hours(stops, pool, p, day):
        stops, total, missing, start, end = make_plan(p, pool)  # re-plan with the hours found
    out_stops = []
    for s in stops:
        h = s.get("hours")
        out_stops.append({
            "start": hhmm(s["st"]), "end": hhmm(s["en"]), "name": s["name"], "category": s["category"],
            "category_label": CATS[s["category"]][0], "icon": CATS[s["category"]][1], "address": s.get("address"),
            "hours_open": hhmm(h[0]) if h and h[0] is not None else None,
            "hours_close": hhmm(h[1]) if h and h[1] is not None else None,
            "hours_status": "verified" if h and h[2] == "verified" else "confirm",
            "hours_snippet": h[3] if h else None, "hours_url": s.get("hours_url") or (s["source_url"] if h else None),
            "est_cost_per_person": s["price"] or CATS[s["category"]][3],
            "cost_note": "Price found on the source page." if s["price"] else "No price on the source; typical estimate.",
            "total_cost": s["cost"], "why": why(s, f"{day:%A}"), "color": COLORS[s["category"]], "description": s.get("description", ""),
            "source_url": s["source_url"], "own_site": s["own_site"],
            "booking_url": s["source_url"] if s["own_site"] or s.get("event") else None,
        })
    add_points(out_stops, p["town"])
    gaps = []
    for a, b in zip(out_stops, out_stops[1:]):
        g = mins(b["start"]) - mins(a["end"])
        if g > 90:
            gaps.append(f"{g // 60}h {g % 60:02d}m free between {a['name']} and {b['name']}")
    who = "Date night" if p["outing"] == "date" else "Girls' night out"
    out = {
        "params": {**p, "start": hhmm(start), "end": hhmm(end)},
        "title": f"{who} in {p['town']}",
        "vibe": (f"{MOODS[p['mood']]}{' · ' + p['theme'] if p.get('theme') else ''} · {len(out_stops)} stops · "
                 f"about ${total} for {p['party']}") if out_stops else "No stops fit these choices. Try a longer window or another mood.",
        "stops": out_stops, "total": total, "gaps": gaps, "missing": missing, "locals_say": locals_,
        "candidates": {k: [{"name": c["name"], "score": c["score"], "url": c["source_url"]} for c in v]
                       for k, v in pool.items()},
        "stats": dict(STATS), "engine": "Tavily search + plain-code planner",
        "made_at": dt.datetime.now().isoformat(timespec="seconds"),
    }
    RUNS.mkdir(exist_ok=True)
    name = f"{p['town']}-{p['outing']}-{p['mood']}{'-allday' if p.get('all_day') else ''}-{p['date']}".replace(" ", "_")
    (RUNS / f"{name}.json").write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--town", default="Raleigh", choices=TOWNS)
    a.add_argument("--outing", default="date", choices=["date", "girls"])
    a.add_argument("--mood", default="relax", choices=list(MOODS))
    a.add_argument("--theme", default="")
    a.add_argument("--budget", type=int, default=150)
    a.add_argument("--party", type=int, default=2)
    a.add_argument("--date", default="2026-12-18")
    a.add_argument("--start", default="18:00")
    a.add_argument("--hours", type=float, default=4)
    a.add_argument("--all-day", action="store_true")
    a.add_argument("--offline", action="store_true")
    x = a.parse_args()
    params = {"town": x.town, "outing": x.outing, "mood": x.mood, "theme": x.theme, "budget": x.budget,
              "party": x.party, "date": x.date, "start": x.start, "hours": x.hours, "all_day": x.all_day}
    r = build(params, offline=x.offline)
    print(r["vibe"], "| credits", r["stats"]["credits"], "| cache", r["stats"]["cache_hits"], "| gaps", r["gaps"])
    for s in r["stops"]:
        print(f"  {s['start']}-{s['end']} {s['name']} [{s['category']}] {s['address']} "
              f"hours={s['hours_open']}-{s['hours_close']} {s['hours_status']} ${s['est_cost_per_person']} {host(s['source_url'])}")
    for m in r["missing"]:
        print(f"  MISSING {m['label']}: {m['reason']} {m['options']}")
    print("candidates:", {k: [c["name"] for c in v] for k, v in r["candidates"].items()})
