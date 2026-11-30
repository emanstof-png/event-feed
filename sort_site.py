#!/usr/bin/env python3
"""sort_site.py: decide which list a group belongs to, from its own website (Eric, Nov 30).

Runs on GitHub right after find_site.py confirms the group's site. Fast and shallow on purpose:
the homepage it already loaded plus ONE "About" page (plain fetch, no browser, no deeper crawl).

  1 labels    the site's own type tag in its code (schema.org JSON-LD or microdata): Synagogue,
              BuddhistTemple, Museum, Embassy, NightClub, BarOrPub, ResearchOrganization ...
              One list from the labels decides it.
  2 read      a snapshot of at most ~600 words: title, site name, description, top headings,
              and the first paragraphs of the About / Mission / Who we are page.
  3 keywords  each list's words, weighted by where they appear (title / description x3,
              headings x2, body x1), with known traps removed ("bar mitzvah", "privacy policy").
              Code decides alone when only one list's words show up, or none at all (main).
  4 meaning   anything mixed or weak is marked for a Haiku read of the snapshot in chat
              (briefs/SORT_REVIEW.md); sort_check.py validates its pick against the snapshot.

Order when two lists fit (Eric's rule, first match wins): nightlife > elite > jewish > meditation >
thinktanks > main. Writes rec["sort"] in the group's onboard/sites/<slug>.json."""
import json, re
from urllib.parse import urljoin, urlparse

import onboard as ob

ORDER = ["nightlife", "elite", "jewish", "meditation", "thinktanks", "main"]

LABELS = {   # schema.org types -> list
    "NightClub": "nightlife", "BarOrPub": "nightlife", "ComedyClub": "nightlife", "MusicVenue": "nightlife",
    "Embassy": "elite", "Museum": "elite", "ArtGallery": "elite",
    "Synagogue": "jewish",
    "BuddhistTemple": "meditation", "HinduTemple": "meditation",
    "ResearchOrganization": "thinktanks",
}

KEYWORDS = {
    "nightlife": r"night ?club|nightlife|cocktails?|dance floor|live music venue|21\+|happy hour|karaoke|comedy club|"
                 r"cabaret|burlesque|\bDJs?\b|\bbar\b|\blounge\b",
    "elite": r"embassy|consulate|ambassador|cultural institute|cultural forum|goethe-institut|instituto cervantes|"
             r"alliance fran|diplomac|museum|art gallery|private club|members'? club|members only|chamber of commerce|"
             r"business council|executive (?:forum|network)",
    "jewish": r"synagogue|\bshul\b|shabbat|shabbos|torah|minyan|havurah|chabad|rabbi|judaism|jewish|kosher|"
              r"kabbalat|talmud|hebrew|mitzvah|tikkun|jcc\b",
    "meditation": r"meditat|sangha|zazen|zendo|dharma|mindfulness|vipassana|buddhis|quaker|friends meeting|"
                  r"contemplative|centering prayer|kirtan|satsang|retreat center",
    "thinktanks": r"think ?tank|public policy|policy research|nonpartisan|non-partisan|senior fellows?|scholars|"
                  r"policy analysis|testimony|policy briefs?|research institute",
}
TRAPS = r"bar mitzvah|bat mitzvah|b'nai mitzvah|bar association|bar exam|navbar|sidebar|toolbar|privacy policy|" \
        r"cookie policy|refund policy|terms and policies|museum passes|gallery of photos|photo gallery|image gallery"
ABOUT = re.compile(r"about|mission|who-we-are|who we are|our-story|our story|history|vision", re.I)


def labels(html):
    found = set()
    s = ob._soup((html or "")[:600000])
    for tag in s.find_all("script", type=lambda t: t and "ld+json" in t):
        try:
            data = json.loads(tag.string or "")
        except Exception:
            continue
        stack = [data]
        while stack:
            n = stack.pop()
            if isinstance(n, list):
                stack.extend(n)
            elif isinstance(n, dict):
                t = n.get("@type")
                for x in (t if isinstance(t, list) else [t]):
                    if isinstance(x, str):
                        found.add(x.split("/")[-1])
                stack.extend(v for v in n.values() if isinstance(v, (list, dict)))
    for el in s.find_all(attrs={"itemtype": True}):
        found.add(el["itemtype"].rstrip("/").split("/")[-1])
    return sorted(found)


def snapshot(html, url, br=None):
    """Title, site name, description, top headings, and the first paragraphs of one About page."""
    s = ob._soup((html or "")[:600000])
    meta = lambda k: next((m.get("content", "") for m in s.find_all("meta") if m.get("property") == k or m.get("name") == k), "")
    title = (s.title.string or "").strip() if s.title and s.title.string else ""
    top = " ".join([meta("og:site_name"), title, meta("description"), meta("og:description")]).strip()
    heads = [h.get_text(" ", strip=True)[:120] for h in s.find_all(["h1", "h2"])[:6]]
    body = ob.visible_text(html)[:4000]
    about_url, about_txt = "", ""
    host = urlparse(url).netloc
    for a in s.find_all("a", href=True):
        u = urljoin(url, a["href"]).split("#")[0]
        if urlparse(u).netloc == host and (ABOUT.search(a.get_text(" ", strip=True)) or ABOUT.search(urlparse(u).path)):
            about_url = u
            break
    if about_url and about_url.rstrip("/") != url.rstrip("/"):
        f = ob.fetch(about_url)                      # one plain fetch, no browser: fast and shallow
        if f["html"] and not f["blocked"]:
            ps = [p.get_text(" ", strip=True) for p in ob._soup(f["html"][:400000]).find_all("p")]
            about_txt = " ".join(p for p in ps if len(p) > 60)[:1800]
    return {"top": top[:600], "headings": heads, "body": body, "about_url": about_url, "about": about_txt}


def scores(snap):
    def clean(t):
        return re.sub(TRAPS, " ", t or "", flags=re.I)
    parts = [(clean(snap["top"]), 3), (clean(" | ".join(snap["headings"])), 2), (clean(snap["body"] + " " + snap["about"]), 1)]
    out, hits = {}, {}
    for L, rx in KEYWORDS.items():
        sc, words = 0, []
        for text, w in parts:
            ms = set(m.group(0).lower() for m in re.finditer(rx, text, re.I))
            sc += w * min(len(ms), 3)
            words += sorted(ms)
        out[L], hits[L] = sc, sorted(set(words))[:8]
    return out, hits


def classify(html, url, name, hint=""):
    """Returns the sort record. decided = a list, or "" when the Haiku read (step 4) is needed."""
    rec = {"labels": [], "label_lists": [], "scores": {}, "words": {}, "code_pick": "", "decided": "", "by": "", "why": ""}
    labs = labels(html)
    rec["labels"] = labs
    lab_lists = sorted({LABELS[x] for x in labs if x in LABELS}, key=ORDER.index)
    rec["label_lists"] = lab_lists
    snap = snapshot(html, url)
    rec["snapshot"] = {k: (v if k != "body" else v[:1500]) for k, v in snap.items()}
    sc, hits = scores(snap)
    rec["scores"], rec["words"] = sc, hits
    strong = [L for L in ORDER[:-1] if sc[L] >= 4]
    weak = [L for L in ORDER[:-1] if sc[L] >= 2]
    rec["code_pick"] = strong[0] if strong else (weak[0] if weak else "main")
    if len(lab_lists) == 1:
        rec.update(decided=lab_lists[0], by="label", why=f"the site labels itself {', '.join(x for x in labs if LABELS.get(x) == lab_lists[0])}")
    elif len(strong) == 1 and all(sc[L] <= 1 for L in ORDER[:-1] if L != strong[0]):
        rec.update(decided=strong[0], by="keywords", why=f"only {strong[0]} words: {', '.join(hits[strong[0]][:5])}")
    elif not weak:
        rec.update(decided="main", by="keywords", why="no words for nightlife, elite, jewish, meditation or think tanks")
    else:
        rec["why"] = "mixed or weak words: " + "; ".join(f"{L} {sc[L]}" for L in ORDER[:-1] if sc[L])
    if hint and rec["decided"] and rec["decided"] != hint:
        rec.update(conflict=f"the site says {rec['decided']}, the group came in as {hint}", decided="", by="")
        rec["why"] += f" | conflicts with the list it came in as ({hint})"
    elif hint and not rec["decided"] and rec["code_pick"] == hint:
        rec.update(decided=hint, by="hint+keywords", why=f"came in as {hint}; the site's words agree ({', '.join(hits.get(hint, [])[:4])})")
    rec["needs_read"] = not rec["decided"]
    return rec
