"""Triangle Day Builder: Streamlit UI.  Run: python app.py  (or: streamlit run app.py)"""
import datetime as dt
import html
import json
import random
from pathlib import Path
from urllib.parse import quote

import streamlit as st

if __name__ == "__main__" and not st.runtime.exists():
    # Started with plain `python app.py` (or an editor's Run button): relaunch through Streamlit.
    import subprocess
    import sys
    sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", __file__, *sys.argv[1:]]))

import agent as A

HERE = Path(__file__).parent
FEEDBACK = HERE / "feedback.json"
E = html.escape

st.set_page_config(page_title="Triangle Day Builder", page_icon=":material/route:", layout="wide")

# ------------------------------------------------------------------ styles (both themes)
st.markdown("""
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,500,1,0&display=block">
<style>
:root{--card:rgba(127,140,133,.08);--line:rgba(127,140,133,.28);--muted:rgba(127,140,133,1);--pine:#1F6F5C;--pine-ink:#1F6F5C;
  --ok-bg:#DDF2E4;--ok-fg:#1E6B3F;--warn-bg:#FCEBD2;--warn-fg:#8A4D00}
@media (prefers-color-scheme:dark){:root{--pine-ink:#5CC4A4;--ok-bg:rgba(111,211,154,.16);--ok-fg:#7FDBA6;--warn-bg:rgba(242,179,94,.16);--warn-fg:#F2B35E}}
.ms{font-family:'Material Symbols Rounded';font-weight:normal;font-style:normal;font-size:20px;line-height:1;display:inline-block;
  vertical-align:middle;-webkit-font-feature-settings:'liga';font-feature-settings:'liga'}
.hero{border-radius:18px;padding:26px 28px;background:linear-gradient(135deg,#123F35 0%,#1F6F5C 60%,#2E8B72 100%);color:#F3FAF6;margin-bottom:6px}
.hero h1{margin:0;font-size:2.2rem;letter-spacing:-.02em;color:#fff}
.hero p{margin:.35rem 0 0;opacity:.92;max-width:62ch}
.hero .chips{margin-top:12px;display:flex;gap:8px;flex-wrap:wrap}
.hero .chip{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.22);border-radius:999px;padding:3px 11px;font-size:.8rem}
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:6px 0 14px}
@media (max-width:800px){.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}}
.tile{border:1px solid var(--line);background:var(--card);border-radius:14px;padding:12px 14px}
.tile .k{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);display:flex;gap:6px;align-items:center}
.tile .v{font-size:1.55rem;font-weight:700;font-variant-numeric:tabular-nums;margin-top:2px}
.tile .s{font-size:.82rem;color:var(--muted)}
.strip{position:relative;height:58px;border-radius:12px;background:var(--card);border:1px solid var(--line);margin:4px 0 26px}
.blk{position:absolute;top:8px;bottom:8px;border-radius:8px;color:#fff;font-size:.78rem;font-weight:600;padding:4px 8px;overflow:hidden;
  white-space:nowrap;text-overflow:ellipsis;display:flex;align-items:center;gap:5px;box-shadow:0 1px 2px rgba(0,0,0,.15)}
.blk .ms{font-size:16px}
.tick{position:absolute;bottom:-20px;font-size:.72rem;color:var(--muted);transform:translateX(-50%);font-variant-numeric:tabular-nums}
.stop{display:grid;grid-template-columns:54px minmax(0,1fr);gap:12px;margin-bottom:12px}
.dot{width:44px;height:44px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;position:relative}
.dot .n{position:absolute;top:-6px;right:-6px;background:var(--pine);color:#fff;border-radius:999px;font-size:.7rem;min-width:18px;height:18px;
  display:flex;align-items:center;justify-content:center;font-weight:700;border:2px solid rgba(255,255,255,.9)}
.card{border:1px solid var(--line);background:var(--card);border-radius:14px;padding:12px 16px;min-width:0}
.card .top{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:baseline}
.card .time{font-variant-numeric:tabular-nums;font-weight:700;color:var(--pine-ink)}
.card .cat{font-size:.8rem;color:var(--muted)}
.card h4{margin:.15rem 0 .25rem;font-size:1.15rem}
.card .cost{font-variant-numeric:tabular-nums;font-weight:700;text-align:right}
.card .cost small{display:block;font-weight:400;color:var(--muted)}
.meta{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:.86rem;color:var(--muted);align-items:center;margin:.2rem 0}
.meta .ms{font-size:17px}
.pill{display:inline-flex;align-items:center;gap:4px;font-size:.76rem;font-weight:700;padding:2px 9px;border-radius:999px}
.pill .ms{font-size:15px}
.ok{background:var(--ok-bg);color:var(--ok-fg)} .warn{background:var(--warn-bg);color:var(--warn-fg)}
.why{font-size:.9rem;margin:.3rem 0}
.links{display:flex;gap:14px;flex-wrap:wrap;font-size:.86rem}
.links a{color:var(--pine-ink);font-weight:600;text-decoration:none}
.budget{display:flex;height:14px;border-radius:999px;overflow:hidden;background:var(--card);border:1px solid var(--line)}
.budget span{height:100%}
.legend{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:.82rem;margin-top:8px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:middle}
.quote{border-left:3px solid var(--pine-ink);padding:6px 12px;margin:8px 0;font-size:.9rem;background:var(--card);border-radius:0 10px 10px 0}
.quote a{font-size:.8rem;color:var(--pine-ink)}
.miss{border:1px dashed var(--line);border-radius:12px;padding:10px 14px;font-size:.88rem;margin-bottom:8px}
.section{font-size:1.05rem;font-weight:700;margin:.4rem 0 .5rem;display:flex;align-items:center;gap:6px}
</style>""", unsafe_allow_html=True)


def ms(name):
    return f'<span class="ms">{E(name)}</span>'


def fmt(t):
    h, m = map(int, t.split(":"))
    return f"{h % 12 or 12}:{m:02d} {'PM' if h >= 12 else 'AM'}"


def plan_text(r):
    P = r["params"]
    lines = [f"{r['title']}, {dt.date.fromisoformat(P['date']):%a %b %-d}"]
    for s in r["stops"]:
        lines.append(f"{fmt(s['start'])} {s['name']} ({s.get('address') or 'see link'}) ~${s['est_cost_per_person']}/person"
                     f"{'' if s['hours_status'] == 'verified' else ', confirm hours'} {s['source_url']}")
    lines.append(f"Estimated ${r['total']} of ${P['budget']}. Planned with Triangle Day Builder.")
    return "\n".join(lines)


def load_feedback():
    try:
        return json.loads(FEEDBACK.read_text())
    except Exception:
        return {}


# ------------------------------------------------------------------ hero
st.markdown(f"""<div class="hero"><h1>Triangle Day Builder</h1>
<p>Plan it, share it, remember it. A date night or a girls' night out in the Research Triangle, where every stop
fits your budget and is checked against its opening hours.</p>
<div class="chips"><span class="chip">{ms('travel_explore')} Live web search by Tavily</span>
<span class="chip">{ms('rule')} Planned by rules, no AI guesswork</span>
<span class="chip">{ms('location_on')} Raleigh · Durham · Chapel Hill · Cary · Apex · Holly Springs · Fuquay-Varina</span></div></div>""",
            unsafe_allow_html=True)

# ------------------------------------------------------------------ planner
MOOD_ICON = {"relax": ":material/spa:", "creative": ":material/palette:", "foodie": ":material/restaurant:",
             "fun": ":material/celebration:"}
THEME_ICON = {"Farmers market + lunch": ":material/storefront:", "Pottery or wreath-making class": ":material/brush:",
              "Cooking class": ":material/soup_kitchen:", "Thrifting + lunch": ":material/shopping_bag:",
              "Old-town stroll + sandwich shop or soda fountain": ":material/directions_walk:",
              "Live event": ":material/confirmation_number:"}

if "surprise" in st.session_state:
    for k, v in st.session_state.pop("surprise").items():
        st.session_state[k] = v

with st.container(border=True):
    c1, c2, c3, c4 = st.columns([1.3, 1.5, 1, 1])
    town = c1.selectbox("Town", A.TOWNS, key="town")
    outing = c2.segmented_control("Outing", ["date", "girls"], key="outing", default="date",
                                  format_func=lambda x: ":material/favorite: Date night" if x == "date" else ":material/groups: Girls' night")
    day = c3.date_input("Date", dt.date(2026, 12, 18), key="day", format="MM/DD/YYYY")
    party = c4.number_input("People", 1, 12, 2, key="party")

    mood = st.pills("Mood", list(A.MOODS), key="mood", default="relax",
                    format_func=lambda m: f"{MOOD_ICON[m]} {A.MOODS[m]}")
    theme = st.pills("Add a theme (optional)", A.THEMES[1:], key="theme",
                     format_func=lambda t: f"{THEME_ICON[t]} {t}")

    c5, c6, c7, c8 = st.columns([2, 1, 1, 1.2])
    budget = c5.slider("Budget for the group ($)", 20, 600, 150, 10, key="budget")
    all_day = c8.toggle("Free all day, you decide", key="all_day")
    start = c6.time_input("Start", dt.time(18, 0), key="start", disabled=all_day, step=900)
    hours = c7.number_input("Hours", 1.0, 12.0, 4.0, 0.5, key="hours", disabled=all_day)

    b1, b2, b3 = st.columns([1.2, 1, 2.2])
    go = b1.button("Build my day", type="primary", use_container_width=True, icon=":material/route:")
    if b2.button("Surprise me", use_container_width=True, icon=":material/casino:"):
        st.session_state["surprise"] = {"mood": random.choice(list(A.MOODS)), "town": random.choice(A.TOWNS),
                                        "theme": random.choice([None] + A.THEMES[1:]), "all_day": random.random() < .35}
        st.session_state["auto_build"] = True
        st.rerun()
    saved = sorted(A.RUNS.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True) if A.RUNS.exists() else []
    pick = b3.selectbox("Saved plans", ["Open a saved plan…"] + [p.stem for p in saved], key="saved",
                        label_visibility="collapsed")

params = {"town": town, "outing": outing or "date", "mood": mood or "relax", "theme": theme or "",
          "budget": int(budget), "party": int(party), "date": day.isoformat(), "start": start.strftime("%H:%M"),
          "hours": hours, "all_day": all_day}

if go or st.session_state.pop("auto_build", False):
    with st.status("Searching the web with Tavily and planning your day…", expanded=False) as status:
        try:
            st.session_state["result"] = A.build(params)
            s = A.STATS
            status.update(label=f"Planned with {s['searches']} Tavily searches ({s['credits']} credits), "
                                f"{s['cache_hits']} from cache", state="complete")
        except Exception as e:
            status.update(label="Couldn't build the plan", state="error")
            st.error(f"{type(e).__name__}: {e}")
elif pick != "Open a saved plan…" and st.session_state.get("loaded") != pick:
    st.session_state["result"] = json.loads((A.RUNS / f"{pick}.json").read_text())
    st.session_state["loaded"] = pick

r = st.session_state.get("result")
if not r:
    st.info("Pick a town, a mood and a budget, then **Build my day**. Or open a saved plan.", icon=":material/lightbulb:")
    st.stop()

# ------------------------------------------------------------------ result
P, stops = r["params"], r["stops"]
d = dt.date.fromisoformat(P["date"])
tab_plan, tab_rate, tab_how = st.tabs([":material/event_note: Your plan", ":material/star: How was it?",
                                       ":material/manage_search: Behind the plan"])

with tab_plan:
    st.markdown(f"### {E(r['title'])}")
    st.caption(f"{d:%A, %B %-d} · {fmt(P['start'])} to {fmt(P['end'])} · {P['party']} "
               f"{'people' if P['party'] > 1 else 'person'} · {r['vibe']}")

    checked = sum(s["hours_status"] == "verified" for s in stops)
    span = f"{fmt(stops[0]['start'])}–{fmt(stops[-1]['end'])}" if stops else "—"
    left = max(0, P["budget"] - r["total"])
    st.markdown(f"""<div class="tiles">
<div class="tile"><div class="k">{ms('pin_drop')} Stops</div><div class="v">{len(stops)}</div><div class="s">{len(r.get('missing') or [])} left out</div></div>
<div class="tile"><div class="k">{ms('schedule')} Time</div><div class="v" style="font-size:1.15rem;padding-top:6px">{span}</div><div class="s">15 min to travel between stops</div></div>
<div class="tile"><div class="k">{ms('payments')} Estimated cost</div><div class="v">${r['total']}</div><div class="s">of ${P['budget']} · ${left} left for tax and tips</div></div>
<div class="tile"><div class="k">{ms('verified')} Hours checked</div><div class="v">{checked}/{len(stops)}</div><div class="s">others say "Confirm hours"</div></div>
</div>""", unsafe_allow_html=True)

    if stops:  # timeline strip across the time window
        w0, w1 = A.mins(P["start"]), A.mins(P["end"])
        span_m = max(60, w1 - w0)
        blocks = "".join(
            f'<div class="blk" style="left:{(A.mins(s["start"]) - w0) / span_m * 100:.2f}%;'
            f'width:{(A.mins(s["end"]) - A.mins(s["start"])) / span_m * 100:.2f}%;background:{s.get("color", "#1F6F5C")}"'
            f' title="{E(s["name"])}">{ms(s.get("icon", "place"))}{E(s["name"])}</div>' for s in stops)
        step = 60 if span_m <= 8 * 60 else 120
        first = (w0 // step + (1 if w0 % step else 0)) * step
        def tick(t):
            x = (t - w0) / span_m * 100
            shift = "-100%" if x > 96 else "0" if x < 4 else "-50%"
            return f'<div class="tick" style="left:{x:.2f}%;transform:translateX({shift})">{fmt(A.hhmm(t)).replace(":00", "")}</div>'
        ticks = "".join(tick(t) for t in range(first, w1 + 1, step))
        st.markdown(f'<div class="strip">{blocks}{ticks}</div>', unsafe_allow_html=True)

    for g in r.get("gaps") or []:
        st.warning(f"{g}. Add a stop or start later.", icon=":material/hourglass_empty:")

    left_col, right_col = st.columns([1.35, 1], gap="large")
    with left_col:
        for i, s in enumerate(stops, 1):
            hrs = (f'<span class="pill ok">{ms("check_circle")} Open {fmt(s["hours_open"])}–{fmt(s["hours_close"])}</span>'
                   if s["hours_status"] == "verified" else f'<span class="pill warn">{ms("help")} Confirm hours</span>')
            links = f'<a href="{E(s["source_url"])}" target="_blank">{ms("open_in_new")} {E(A.host(s["source_url"]))}</a>'
            if s.get("hours_url") and s["hours_url"] != s["source_url"]:
                links += f'<a href="{E(s["hours_url"])}" target="_blank">{ms("schedule")} Hours source</a>'
            if s.get("booking_url"):
                links += f'<a href="{E(s["booking_url"])}" target="_blank">{ms("event_available")} Book or request a quote</a>'
            st.markdown(f"""<div class="stop"><div class="dot" style="background:{s.get('color', '#1F6F5C')}">{ms(s.get('icon', 'place'))}<span class="n">{i}</span></div>
<div class="card"><div class="top"><div><span class="time">{fmt(s['start'])} – {fmt(s['end'])}</span>
<span class="cat"> · {E(s.get('category_label', s['category']))}</span><h4>{E(s['name'])}</h4></div>
<div class="cost">${s['est_cost_per_person']}/person<small>${s['total_cost']} for {P['party']}</small></div></div>
<div class="meta"><span>{ms('location_on')} {E(s.get('address') or 'Address on the source page')}</span>{hrs}</div>
<div class="why">{E(s.get('why') or '')}</div>
<div class="meta" style="font-size:.8rem">{E(s.get('cost_note', ''))}</div>
<div class="links">{links}</div></div></div>""", unsafe_allow_html=True)
        for m in r.get("missing") or []:
            opts = f" Options found: {', '.join(m['options'])}." if m.get("options") else ""
            st.markdown(f'<div class="miss">{ms("do_not_disturb_on")} <b>{E(m["label"])}</b> left out: {E(m["reason"])}.{E(opts)}</div>',
                        unsafe_allow_html=True)

    with right_col:
        pts = [s for s in stops if s.get("lat")]
        st.markdown(f'<div class="section">{ms("map")} Route</div>', unsafe_allow_html=True)
        if pts:
            import pydeck as pdk
            data = [{"lat": s["lat"], "lon": s["lon"], "n": str(i), "name": s["name"],
                     "color": [int(s["color"][k:k + 2], 16) for k in (1, 3, 5)]} for i, s in
                    enumerate(stops, 1) if s.get("lat")]
            path = [{"path": [[x["lon"], x["lat"]] for x in data]}]
            lat = sum(x["lat"] for x in data) / len(data)
            lon = sum(x["lon"] for x in data) / len(data)
            spread = max(max(x["lat"] for x in data) - min(x["lat"] for x in data),
                         max(x["lon"] for x in data) - min(x["lon"] for x in data))
            zoom = 13 if spread < .02 else 12 if spread < .06 else 11 if spread < .15 else 10
            st.pydeck_chart(pdk.Deck(
                map_style=None,  # Streamlit's own base map, follows the app theme
                initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=zoom),
                layers=[pdk.Layer("PathLayer", path, get_path="path", get_width=4, width_min_pixels=3,
                                  get_color=[31, 111, 92, 200]),
                        pdk.Layer("ScatterplotLayer", data, get_position="[lon, lat]", get_fill_color="color",
                                  get_radius=60, radius_min_pixels=10, radius_max_pixels=14, stroked=True,
                                  get_line_color=[255, 255, 255], line_width_min_pixels=2, pickable=True),
                        pdk.Layer("TextLayer", data, get_position="[lon, lat]", get_text="n", get_size=13,
                                  get_color=[255, 255, 255])],
                tooltip={"text": "{n}. {name}"}), height=300)
            st.caption(f"{len(pts)} of {len(stops)} stops on the map (from their addresses, via OpenStreetMap).")
        else:
            st.caption("No street addresses were found, so there's nothing to map yet.")

        st.markdown(f'<div class="section">{ms("pie_chart")} Where the money goes</div>', unsafe_allow_html=True)
        if stops:
            segs = "".join(f'<span style="width:{s["total_cost"] / P["budget"] * 100:.2f}%;background:{s["color"]}" '
                           f'title="{E(s["name"])}: ${s["total_cost"]}"></span>' for s in stops)
            leg = "".join(f'<span><i style="background:{s["color"]}"></i>{E(s["name"])} ${s["total_cost"]}</span>' for s in stops)
            leg += f'<span><i style="background:var(--line)"></i>Left ${left}</span>'
            st.markdown(f'<div class="budget">{segs}</div><div class="legend">{leg}</div>', unsafe_allow_html=True)
            st.caption("Estimates. Prices come from the source page where shown, otherwise a typical price.")

        st.markdown(f'<div class="section">{ms("forum")} What locals are saying</div>', unsafe_allow_html=True)
        for l in (r.get("locals_say") or [])[:3]:
            st.markdown(f'<div class="quote">{E(l["quote"][:200])}…<br><a href="{E(l["url"])}" target="_blank">'
                        f'{E(A.host(l["url"]))} ↗</a></div>', unsafe_allow_html=True)
        if not r.get("locals_say"):
            st.caption("No local posts found for this search.")
        st.caption("Posts from Reddit and TikTok are opinions and aren't checked.")

        st.markdown(f'<div class="section">{ms("share")} Share the plan</div>', unsafe_allow_html=True)
        text = plan_text(r)
        s1, s2 = st.columns(2)
        s1.link_button("Text it", "sms:?&body=" + quote(text), icon=":material/sms:", use_container_width=True)
        s2.link_button("Email it", "mailto:?subject=" + quote("Our Triangle day plan") + "&body=" + quote(text),
                       icon=":material/mail:", use_container_width=True)
        with st.expander("Copy the plan as text"):
            st.code(text, language=None)

with tab_rate:
    fb = load_feedback()
    plan_id = f"{P['town']}-{P['date']}-{P['mood']}"
    st.caption("Everyone who went can rate each stop. Ratings are saved with the app.")
    who = st.text_input("Your name", key="rater")
    for i, s in enumerate(stops):
        st.markdown(f"**{i + 1}. {s['name']}**")
        st.feedback("stars", key=f"stars-{plan_id}-{i}")
        st.text_area("How was it?", key=f"note-{plan_id}-{i}", label_visibility="collapsed", placeholder="How was it?")
        prior = fb.get(plan_id, {}).get(s["name"], [])
        if prior:
            st.caption(" · ".join(f"{x['who'] or 'Someone'}: {'★' * x['stars']} {x['note']}" for x in prior))
    if stops and st.button("Save my ratings", icon=":material/save:"):
        entry = fb.setdefault(plan_id, {})
        for i, s in enumerate(stops):
            sv, note = st.session_state.get(f"stars-{plan_id}-{i}"), st.session_state.get(f"note-{plan_id}-{i}", "")
            if sv is not None or note:
                entry.setdefault(s["name"], []).append({"who": who, "stars": (sv + 1) if sv is not None else 0, "note": note})
        FEEDBACK.write_text(json.dumps(fb, indent=2))
        st.toast("Ratings saved", icon=":material/check:")
        st.rerun()

with tab_how:
    s = r.get("stats", {})
    st.markdown(f"**How this plan was made:** {r.get('engine', '')}. "
                f"{s.get('searches', 0)} Tavily searches ({s.get('credits', 0)} credits) and {s.get('cache_hits', 0)} "
                f"answered from cache. Each search returns page text; plain rules read names, hours, addresses and prices "
                f"from it, then try every order of the stops and keep the plan that fits your hours, meal times and budget.")
    for cat, cands in (r.get("candidates") or {}).items():
        label = A.CATS.get(cat, (cat,))[0]
        chosen = {x["name"] for x in stops}
        with st.expander(f"{label}: {len(cands)} options considered", icon=":material/" + A.CATS.get(cat, ("", "list"))[1] + ":"):
            if not cands:
                st.caption("Nothing usable came up for this search.")
            for c in cands:
                mark = "Chosen · " if c["name"] in chosen else ""
                st.markdown(f"- {mark}**{c['name']}** · score {c['score']} · [{A.host(c['url'])}]({c['url']})")
    st.caption(f"Made {r.get('made_at', '')}")
