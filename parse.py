"""Pull venue facts out of Tavily page text with plain rules: names, hours, address, price, event times.
No AI. Every value carries the snippet it came from so the UI can show where it was found."""
import re

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_RE = r"(mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:r(?:s(?:day)?)?)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)"
T = r"(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?|am|pm)?"
RANGE_RE = re.compile(T + r"\s*(?:-|–|—|to|until)\s*" + T + r"|(noon|midnight)", re.I)
TIME_RANGE_RE = re.compile(T + r"\s*(?:-|–|—|to|until)\s*" + T, re.I)
ADDR_RE = re.compile(
    r"\b\d{2,5}\s+(?:[NSEW]\.?\s+)?[A-Z0-9][A-Za-z0-9.'\- ]{1,40}?\s"
    r"(?:St|Street|Rd|Road|Ave|Avenue|Blvd|Boulevard|Dr|Drive|Ln|Lane|Pkwy|Parkway|Way|Pl|Place|Ct|Court|Hwy|Highway|Sq|Square|Cir|Circle|Promenade|Pike|Trl|Trail|Plaza)\b\.?(?:\s(?:Pl|Place|Way|Dr|Ct|Blvd))?\.?"
    r"(?:,?\s*(?:Suite|Ste\.?|Unit|#)\s*[\w-]+)?"
    r"(?:,\s*[A-Z][A-Za-z .-]{2,20})?(?:,?\s*(?:NC|North Carolina))?(?:\s+\d{5})?")
PRICE_RE = re.compile(r"\$\s?(\d{1,3})(?:\.\d{2})?(?!\d)")
LISTICLE_RE = re.compile(r"\b(best|top \d*|\d+ (?:best|great|unique|fun|cozy|romantic)|ideas|guide|things to do|where to|spots|"
                         r"near me|updated|reviews?|list|roundup|calendar|events? (?:in|list|this))\b", re.I)
AGGREGATORS = ("yelp.", "tripadvisor.", "reddit.", "tiktok.", "facebook.", "instagram.", "opentable.", "google.",
               "youtube.", "x.com", "twitter.", "pinterest.", "birdeye.", "fresha.", "groupon.", "mapquest.",
               "lemon8", "eatoutmap.", "eventbrite.", "patch.com", "allevents.", "ticketmaster.")


def to_min(h, m, ap, hint_pm=None):
    h, m = int(h), int(m or 0)
    if h > 24 or m > 59:
        return None
    ap = (ap or "").lower().replace(".", "")
    if ap == "pm" and h < 12:
        h += 12
    elif ap == "am" and h == 12:
        h = 0
    elif not ap and hint_pm is not None:
        if hint_pm and h < 12 and h <= 11 and not (5 <= h <= 11 and hint_pm == "open"):
            h += 12
    return h * 60 + m


def _range(mt):
    h1, m1, a1, h2, m2, a2 = mt.groups()[:6]
    if h1 is None:
        return None
    close = to_min(h2, m2, a2)
    if not a2 or close is None:
        return None  # need an am/pm on the closing time to trust it
    if a1:
        open_ = to_min(h1, m1, a1)
    else:  # "11-10pm": 5..11 means morning, 12 noon, 1..4 afternoon
        h = int(h1)
        open_ = to_min(h1, m1, "am" if 5 <= h <= 11 else "pm")
    if open_ is None:
        return None
    if close <= open_:
        close += 24 * 60  # past midnight
    if close - open_ < 60 or close - open_ > 20 * 60:
        return None
    return open_, close


def _days_in(text):
    """Weekday indexes named in a short text: 'Mon-Fri', 'Saturday', 'daily', 'Tue - Sun'."""
    t = text.lower()
    if re.search(r"\b(daily|every ?day|7 days|seven days|mon(?:day)?\s*(?:-|–|to|through)\s*sun(?:day)?)\b", t):
        return set(range(7))
    out = set()
    for a, b in re.findall(DAY_RE + r"\s*(?:-|–|—|to|through|thru)\s*" + DAY_RE, t):
        i, j = DAYS.index(a[:3]), DAYS.index(b[:3])
        k = i
        while True:
            out.add(k)
            if k == j:
                break
            k = (k + 1) % 7
    for d in re.findall(DAY_RE, t):
        out.add(DAYS.index(d[:3]))
    return out


def hours_for(text, weekday):
    """Opening hours for weekday (0=Mon) from page text.
    Returns (open_min, close_min, status, snippet): status 'verified' when the day is named
    (or 'daily'), 'general' when one range appears with no day, 'closed' when the day is marked closed."""
    if not text:
        return None
    flat = re.sub(r"[ \t]+", " ", text)
    flat = re.sub(r"\bnoon\b", "12pm", flat, flags=re.I)
    flat = re.sub(r"\bmidnight\b", "12am", flat, flags=re.I)
    best_general = None
    ranges = []
    for line in re.split(r"\n|(?<=\.)\s|;|\|", flat):
        if len(line) > 400:
            continue
        days = _days_in(line)
        if weekday in days and re.search(r"\bclosed\b", line, re.I) and not TIME_RANGE_RE.search(line):
            return (None, None, "closed", line.strip()[:120])
        for mt in TIME_RANGE_RE.finditer(line):
            rg = _range(mt)
            if not rg:
                continue
            pre = line[max(0, mt.start() - 60):mt.start()]
            d = _days_in(pre) or days
            ranges.append(rg)
            if weekday in d:
                return (*rg, "verified", line.strip()[:120])
            if not d and best_general is None and re.search(r"hour|open|daily", line + pre, re.I):
                best_general = (*rg, "general", line.strip()[:120])
    return best_general


def address(text, town=None):
    cands = [re.sub(r"\s+", " ", m.group(0)).strip(" ,.") for m in ADDR_RE.finditer(text or "")]
    cands = [c for c in cands if not re.match(r"^(19|20)\d{2}\s", c)]  # skip years like "2026 Best..."
    if town:
        local = [c for c in cands if town.lower() in c.lower()]
        if local:
            return local[0]
    nc = [c for c in cands if "NC" in c or "North Carolina" in c]
    return (nc or cands or [None])[0]


def price(text):
    vals = sorted(int(v) for v in PRICE_RE.findall(text or "") if 3 <= int(v) <= 300)
    if not vals:
        return None
    return vals[len(vals) // 2]


GENERIC_WORDS = {"downtown", "raleigh", "durham", "cary", "chapel", "hill", "apex", "holly", "springs", "fuquay", "varina",
                 "nc", "north", "carolina", "the", "best", "fine", "dining", "restaurant", "restaurants", "lunch", "dinner",
                 "cafe", "food", "eat", "places", "spots", "home", "page", "official", "site", "welcome", "to", "in", "of",
                 "and", "&", "contact", "location", "locations", "us", "about", "menu", "hours", "spa", "massage", "shop",
                 "shops", "events", "event", "class", "classes", "market", "near", "me"}


def is_generic(name):
    words = re.findall(r"[a-z&']+", (name or "").lower())
    return not words or all(w.strip("'") in GENERIC_WORDS for w in words)


def _domain_words(url):
    return re.sub(r"^https?://(www\.)?", "", (url or "").lower()).split("/")[0].replace("-", "")


def clean_title(title, url=""):
    """The venue's name from a page title: prefer the part of the title that matches the domain."""
    parts = [x.strip() for x in re.split(r"\s[|–—-]\s|\s·\s|:\s|\s\|", title or "") if x.strip()]
    if not parts:
        return ""
    dom = _domain_words(url)
    def hits(part):
        return sum(1 for w in re.findall(r"[a-z]{3,}", part.lower().replace("'", "")) if w in dom and w not in GENERIC_WORDS)
    best = max(parts, key=lambda x: (hits(x), not is_generic(x), -parts.index(x)))
    best = re.sub(r"^(Official Site|Welcome to)\s+", "", best, flags=re.I)
    best = re.sub(r"\s#?\d{2,5}$", "", best)  # store numbers: "Jimmy John's 3436"
    return best.strip(" -|,")


GUIDE_TITLE = re.compile(r"\b(restaurants|markets|shops|stores|spots|places|classes|workshops|studios|spas|cafes|bars|"
                         r"things|ideas|events|activities|eats|guide|news|magazine|calendar|directory|near me|"
                         r"\d+\s+\w+)\b", re.I)
ANY_DATE = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b", re.I)


def is_guide(title, url, raw):
    """A page about many places (guide, list, news, directory) rather than one venue's own site."""
    return is_listicle(title, url) or bool(GUIDE_TITLE.search(title or "")) or len(venues_from_list(raw or "", limit=6)) >= 6


def dated_elsewhere(text, date):
    """True when a single-event page names some date but not the chosen one."""
    return bool(ANY_DATE.search(text or "")) and event_on(text, date) is None


def is_aggregator(url):
    u = url.lower()
    return any(a in u for a in AGGREGATORS)


def is_listicle(title, url):
    return bool(LISTICLE_RE.search(title or "")) or is_aggregator(url)


HEAD_RE = re.compile(r"^(?:#{2,4}\s*|\*\*|\d{1,2}[.)]\s+\**)\s*(?:\d{1,2}[.)]\s*)?([A-Z][^\n#*]{2,60}?)\**\s*$", re.M)
BAD_HEAD = re.compile(r"\b(best|top|our|why|how|what|where|faq|conclusion|related|share|comments?|subscribe|more|"
                      r"tips|final|about|contact|table of contents|menu|hours|location|newsletter|follow|search)\b", re.I)


def venues_from_list(text, town=None, limit=8):
    """Venue names named as headings in a list article, with the text under each heading."""
    out = []
    heads = [(m.start(), m.group(1).strip(" :–-")) for m in HEAD_RE.finditer(text or "")]
    for i, (pos, name) in enumerate(heads):
        if BAD_HEAD.search(name) or len(name.split()) > 7 or name.lower() == (town or "").lower():
            continue
        end = heads[i + 1][0] if i + 1 < len(heads) else pos + 1500
        body = text[pos:min(end, pos + 1500)]
        out.append({"name": name, "text": body})
        if len(out) >= limit:
            break
    return out


EVENT_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)\b", re.I)


def event_on(text, date):
    """(start_min, snippet) if the text mentions the date (e.g. 'Dec 19', 'December 19', '12/19') and a time near it."""
    pats = [rf"\b{date:%b}\.?\s+{date.day}\b", rf"\b{date:%B}\s+{date.day}\b", rf"\b{date.month}/{date.day}\b",
            rf"\b{date:%A},?\s+{date:%B}\s+{date.day}\b"]
    for p in pats:
        m = re.search(p, text or "", re.I)
        if m:
            near = text[m.start():m.start() + 200]
            t = EVENT_TIME_RE.search(near)
            start = to_min(t.group(1), t.group(2), t.group(3)) if t else None
            return start, near.strip()[:140]
    return None


def own_site(title, url):
    """True when the page looks like the venue's own website: a word of its name is in the domain."""
    if is_aggregator(url):
        return False
    dom = re.sub(r"^https?://(www\.)?", "", url.lower()).split("/")[0].replace("-", "")
    words = [w for w in re.findall(r"[a-z]{4,}", (title or "").lower().replace("'", "")) if w not in GENERIC_WORDS]
    return any(w in dom for w in words)


def near(text, name, span=700):
    """Text right after the first mention of name, for facts in a guide or list page."""
    i = (text or "").lower().find(name.lower()[:25])
    return text[i:i + span] if i >= 0 else ""


NOT_VENUE = re.compile(
    r"^(go|get|head|bike|flex|explore|choose|visit|call|send|try|take|grab|book|plan|see|enjoy|catch|check|learn|"
    r"find|make|join|shop|eat|walk|tour|stroll|sip|play)\b|\b(parking|classes|memberships?|schedule|included|safety|"
    r"supplies|upcoming|welcome|quick|links|types|qualify|includes|good to know|answers?|questions?|reservations?|"
    r"pedicures?|baths?|experience|studios,|paint-your-own|real clay|firing|camp|recovering|which one|nobody|similar|"
    r"amenities|reviews?|terms|privacy|policy|sorry|results|gallery|faq|cart|login|sign in|sign up|blog|share|"
    r"cookies?|articles?|interesting|might|subscribe|newsletter|"
    r"images?|videos?|related|popular|nearby|recent|featured|categories|overview|description|details|photos?|map|directions)\b|\d{1,2}(st|nd|rd|th)\b|\?$",
    re.I)
LOC_SUFFIX = re.compile(r"\s*(?:\(([^)]+)\)|\s[—–-]\s(.+))$")


def venue_name(raw):
    """Clean a list heading into (name, place) or None when it isn't a venue name."""
    name = raw.strip(" *:#")
    place = None
    m = LOC_SUFFIX.search(name)
    if m:
        place = (m.group(1) or m.group(2) or "").strip()
        name = name[:m.start()].strip()
    if name.endswith(".") or re.match(r"(?i)(meet|join|find|visit) us\b", name):
        return None
    if not name or NOT_VENUE.search(name) or len(name.split()) > 6 or not re.search(r"[A-Z]", name) or is_generic(name):
        return None
    return name, place
