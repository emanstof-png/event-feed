#!/usr/bin/env python3
"""find_site.py: find each group's own website, in a fixed order (Eric, Nov 29). Runs on GitHub.

The waterfall stops at the first candidate that passes the check:
  1 eric        the URL Eric gave with the name
  2 github      GitHub search: 4 queries through DuckDuckGo / Bing (find_calendars.search), no key
  3 searxng     the same 4 queries through SearXNG (Google, Bing, Brave and others at once), run inside the job
  4 chat        candidates from searches run in chat (the skill puts them in the queue)
After 4, the group goes into onboard/needs_eric.csv (needs_eric.py) for Eric to fix himself.

Every candidate gets the same check, in code: the page loads (plain fetch, then browser, then
stealth), it is not a listing, news or social site, and the site's own identity (title, site
name, first heading, domain) matches the group's name. A Meetup / Luma / Eventbrite organizer
page counts only when no own site passes.
Writes onboard/sites/<slug>.json: every candidate tried, from which step, and why it passed or failed.

Queue (onboard/queue.json), run by the "Onboard (no secrets)" job:
  {"id": "...", "mode": "find_site", "groups": [
     {"name": "Hill Havurah", "list": "optional", "url": "optional, from Eric", "type": "optional, e.g. synagogue",
      "candidates": [{"url": "https://...", "source": "chat"}]}]}
A group already FOUND is skipped unless the group has "force": true. Steps 1 and 2 run once per group;
later runs only check the new candidates they are given."""
import json, os, re, time
from datetime import datetime
from urllib.parse import urlparse

import onboard as ob

OUT = os.path.join(ob.OUT, "sites")
LISTING = re.compile(
    r"(^|\.)(facebook|instagram|linkedin|twitter|x|youtube|tiktok|pinterest|reddit|quora|yelp|tripadvisor|"
    r"wikipedia|wikimedia|allevents|patch|washingtonian|washington\.org|dc\.events|eventful|evensi|"
    r"guidestar|candid|causeiq|propublica|charitynavigator|bbb|yellowpages|manta|bizapedia|chamberofcommerce|"
    r"mapquest|google|bing|duckduckgo|nextdoor|timeout|dcist|washingtoncitypaper|washingtonpost|nytimes|axios|"
    r"opentable|foursquare|idealist|volunteermatch|apple|amazon|indeed|glassdoor|zoominfo|crunchbase|"
    r"dc\.gov|wtop|nbcwashington|fox5dc|wusa9|thingstodo|washingtonjewishweek|rssing|"
    r"eventbrite\.[a-z.]+/(?!o/)|meetup\.com/find)", re.I)
PLATFORM = re.compile(r"(^|\.)(meetup\.com|lu\.ma|luma\.com|partiful\.com|eventbrite\.[a-z.]+)$", re.I)
STOP = {"the", "of", "and", "a", "an", "at", "in", "for", "on", "dc", "d.c", "washington", "greater", "metro", "area",
        "center", "centre", "community", "group", "society", "club", "association", "institute", "foundation",
        "organization", "inc", "llc", "events", "event", "program", "programs", "series", "meetup", "institution"}


def words(s):
    return [w for w in re.findall(r"[a-z0-9]+", (s or "").lower().replace("'", ""))]


def name_parts(name):
    """'Reva (Adas Israel)' -> core 'Reva', parent 'Adas Israel'; '(IMCW)' -> acronym."""
    m = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", name.strip())
    core, paren = (m.group(1), m.group(2)) if m else (name.strip(), "")
    acr = paren if re.fullmatch(r"[A-Z&]{3,8}", paren or "") else ""
    place = bool(paren) and not acr and bool(DC_AREA.fullmatch(paren.strip()) or re.fullmatch(r"(?:[A-Z][a-z]+ ?){1,3}", paren.strip()) and DC_AREA.search(paren))
    parent = "" if (acr or place) else paren      # "(College Park)" is a location, "(Adas Israel)" a parent
    if not acr and re.fullmatch(r"[A-Z&]{3,8}", core):
        acr = core
    toks = [w for w in words(core) if w not in STOP and len(w) >= 3]
    return core, parent, toks, acr.lower()     # only stated acronyms: guessed initials match the wrong sites


DC_AREA = re.compile(
    r"Washington,?\s*D\.?\s?C\.?|District of Columbia|\bD\.C\.|\bDC\b|\b(?:20[0-9]|21[0-2]|22[0-3])\d\d\b|Maryland|Virginia|"
    r"\b(?:MD|VA)\b|Arlington|Alexandria|Bethesda|Silver Spring|Rockville|Takoma|Fairfax|Falls Church|Reston|"
    r"Capitol Hill|Georgetown|Dupont|Adams Morgan|Chevy Chase|Potomac|McLean|College Park|Hyattsville|Greenbelt|"
    r"Gaithersburg|Kensington|Wheaton|Annandale|Herndon|Leesburg|Columbia Heights|Navy Yard|Shaw|Brookland", re.I)


def identity(html, url):
    s = ob._soup((html or "")[:400000])
    bits = []
    if s.title and s.title.string:
        bits.append(s.title.string)
    for prop in ("og:site_name", "og:title", "application-name", "twitter:title"):
        m = s.find("meta", attrs={"property": prop}) or s.find("meta", attrs={"name": prop})
        if m and m.get("content"):
            bits.append(m["content"])
    h1 = s.find("h1")
    if h1:
        bits.append(h1.get_text(" ", strip=True)[:120])
    host = urlparse(url).netloc.lower().replace("www.", "")
    return " ".join(bits)[:600], host


def check(url, name, br, log):
    """Does this URL load, and is it this group's own site? Never raises."""
    res = {"url": url, "ok": False, "reason": "", "title": "", "status": None, "how": ""}
    host = urlparse(url).netloc.lower()
    if not url.startswith("http") or not host:
        res["reason"] = "not a web address"; return res
    if LISTING.search(host + urlparse(url).path):
        res["reason"] = "listing, news or social site, not the group's own"; return res
    f = ob.fetch(url); how = "plain"
    html, final, status = f["html"], f["final"], f["status"]
    if f["blocked"] or not html or len(ob.visible_text(html)) < 200:
        r = br.render(url); how = "browser"
        if r["html"] and not r["blocked"]:
            html, final, status = r["html"], r["final"], r["status"]
        else:                                   # blocked, or failed to load both ways: try the stealth browser
            st = ob.stealth_fetch(url); how = "stealth"
            if st["html"] and not st["blocked"]:
                html, status = st["html"], st["status"]
    res.update(status=status, how=how)
    if not html or (status or 0) >= 400:
        res["reason"] = f"does not load (HTTP {status})"; return res
    ident, fhost = identity(html, final or url)
    if not ident.strip() and how == "plain":     # title built by script (Wix and similar): load once in the browser
        r = br.render(url)
        if r["html"] and not r["blocked"]:
            html, final, status, how = r["html"], r["final"], r["status"], "browser"
            ident, fhost = identity(html, final or url)
            res.update(status=status, how=how)
    if not ident.strip():                        # no title or heading tags at all: the top lines of the page are its name
        ident = re.sub(r"\s+", " ", ob.visible_text(html)[:300])
    res["title"], res["final"] = ident[:160], final or url
    res["_html"] = html                      # kept in memory for sort_site.py, never written to the receipt
    text = ob.visible_text(html)[:60000]
    loc = DC_AREA.search(text)
    if not loc:                       # same name, other city (Kesher Israel: kesherisrael.org vs kesher.org)
        res["reason"] = "no DC-area address, ZIP or town on the page"; return res
    res["dc_area"] = loc.group(0)
    core, parent, toks, acr = name_parts(name)
    idw = set(words(ident)) | set(words(fhost.replace(".", " ").replace("-", " ")))
    label = re.sub(r"[^a-z0-9]", "", fhost.split(".")[-2] if fhost.count(".") >= 1 else fhost)
    hit = [t for t in toks if t in idw or t in label]
    share = len(hit) / len(toks) if toks else 0
    acr_ok = bool(acr) and (acr in idw or label == acr or label.startswith(acr))
    joined = "".join(toks)
    dom_ok = len(joined) >= 6 and joined[:12] in label
    if parent:      # a program of a bigger group: the parent's site, with the program named on the page
        p_toks = [w for w in words(parent) if w not in STOP and len(w) >= 3]
        p_hit = [t for t in p_toks if t in idw or t in label]
        page_txt = set(words(ob.visible_text(html)[:5000])) | set(words(urlparse(final or url).path))
        ok = bool(p_toks) and len(p_hit) / len(p_toks) >= 0.6 and all(t in page_txt for t in toks)
        res["ok"], res["reason"] = ok, (f"parent site matches ({', '.join(p_hit)}) and page names {core}" if ok
                                        else f"parent '{parent}' or program '{core}' not found on the site")
        return res
    # the name must be in the site's OWN identity (title, site name, description, first heading), not just its body:
    # a directory that mentions the group is not the group's site (jewishwashington.com for Capitol Jewish Forum)
    named = len(words(core)) >= 2 and re.search(r"\b" + re.escape(core.lower()) + r"\b", ident.lower())
    ok = share >= 0.6 or acr_ok or dom_ok or bool(named)
    res["ok"] = ok
    res["reason"] = ((f"site identity matches: {', '.join(hit) or acr or label}" if (share >= 0.6 or acr_ok or dom_ok)
                      else f"the page names '{core}' (renamed or umbrella site)") + f"; DC area: {loc.group(0)}" if ok
                     else f"site identity '{ident[:80]}' / {fhost} does not match {core}")
    return res


SEARX = os.environ.get("SEARXNG_URL", "http://localhost:8888")


def searx(q):
    """SearXNG's JSON results for one query. Never raises."""
    import requests
    try:
        r = requests.get(SEARX + "/search", params={"q": q, "format": "json", "language": "en-US"}, timeout=25)
        data = r.json()
        urls = [x.get("url", "") for x in data.get("results", []) if x.get("url", "").startswith("http")]
        return urls[:10], "" if urls else f"0 results (engines that failed: {', '.join(e[0] for e in data.get('unresponsive_engines', [])[:5])})"
    except Exception as e:
        return [], f"{type(e).__name__}: {str(e)[:100]}"


def own_page(site_url, html, name, br, log):
    """The group's own page on a bigger organization's site, one click from where we landed (Nov 30).
    Capitol Jewish Forum is /cjf on American Friends of Lubavitch's site. Only used when the landing page's
    title does not carry the group's full name. Returns (check result, html) or (None, "")."""
    core, parent, toks, acr = name_parts(name)
    ident, _ = identity(html, site_url)
    if core.lower() in ident.lower():
        return None, ""
    sig = [w for w in words(core) if w not in {"the", "of", "and", "for", "a", "an", "at", "in"}]
    initials = "".join(w[0] for w in sig) if len(sig) >= 2 else ""
    host = urlparse(site_url).netloc.lower()
    found = []
    for a in ob._soup((html or "")[:600000]).find_all("a", href=True):
        u = ob.urljoin(site_url, a["href"]).split("#")[0]
        p = urlparse(u)
        if p.netloc.lower() != host or not p.path.strip("/"):
            continue
        path, text = p.path.lower(), a.get_text(" ", strip=True).lower()
        last = path.strip("/").split("/")[-1]
        if (core.lower() in text or (len(toks) >= 2 and all(t in path for t in toks[:3]))
                or (len(initials) >= 3 and last == initials.lower()) or (acr and last == acr)):
            found.append(u)
    for u in list(dict.fromkeys(found))[:2]:
        r = check(u, name, br, log)
        log(f"    [own page] {u[:90]} -> {'PASS' if r['ok'] else 'fail'}: {r['reason'][:80]}")
        if r["ok"] and core.lower() in (r.get("title") or "").lower() + " " + ob.visible_text(r.get("_html", ""))[:400].lower():
            return r, r.get("_html", "")
    return None, ""


def queries(name, typ):
    core, parent, toks, acr = name_parts(name)
    q = [f'"{core}" "{parent}"' if parent else f'"{core}" Washington DC',
         f'"{core}" {typ}' if typ else f'"{core}" official site',
         f'"{core}" events calendar',
         f'{parent} {core}' if parent else f'{core} DC',
         f'{core} {typ} Washington DC'.replace("  ", " ")]          # unquoted: some engines return nothing for quotes
    return list(dict.fromkeys(q))


def rank(hits_by_q, name):
    core, parent, toks, acr = name_parts(name)
    score, first = {}, {}
    for q, hits in hits_by_q.items():
        for u in hits:
            p = urlparse(u)
            host = p.netloc.lower()
            if LISTING.search(host + p.path):
                continue
            key = u if (parent or PLATFORM.search(host)) else f"https://{host.replace('www.', '', 1)}/"
            label = re.sub(r"[^a-z0-9]", "", host.replace("www.", "").split(".")[0])
            s = score.get(key, 0) + 1
            if key not in score:
                s += 2 * any(t in label for t in toks) + 2 * (bool(acr) and acr in label) - 1 * bool(PLATFORM.search(host))
            score[key] = s
            first.setdefault(key, q)
    return sorted(score, key=lambda k: -score[k])[:4], score


def run(groups, br, log):
    os.makedirs(OUT, exist_ok=True)
    summary = {}
    for g in groups:
        name = g["name"].strip()
        path = os.path.join(OUT, ob.slug(name) + ".json")
        fresh = {"name": name, "tried": [], "steps_run": []}
        rec = json.load(open(path, encoding="utf-8")) if os.path.exists(path) and not g.get("force") else fresh
        if rec.get("verdict") == "FOUND" and not g.get("force"):
            log(f"== {name}: already found ({rec.get('url')}), skipped"); summary["FOUND"] = summary.get("FOUND", 0) + 1; continue
        log(f"== {name}")
        tried_urls = {t["url"] for t in rec["tried"]}
        platform_ok = None

        def attempt(url, source):
            nonlocal platform_ok
            if url in tried_urls:
                return False
            tried_urls.add(url)
            r = check(url, name, br, log); r["source"] = source
            rec["tried"].append(r)
            log(f"    [{source}] {url[:90]} -> {'PASS' if r['ok'] else 'fail'}: {r['reason'][:90]}")
            html_kept = r.pop("_html", "")
            r["_html"] = html_kept if r["ok"] else ""
            if not r["ok"] and html_kept and r["reason"].startswith("site identity"):
                # a parent organization's site (loads, DC area) that names the group one click deeper
                sub, sub_html = own_page(r.get("final") or url, html_kept, name, br, log)
                if sub:
                    sub["source"] = source + " > own page"; sub["_html"] = sub_html
                    rec["tried"].append(sub)
                    rec.update(verdict="FOUND", url=sub.get("final") or sub["url"], source=source,
                               program_of=r.get("final") or url)
                    rec["_html"] = sub_html
                    return True
            if r["ok"] and PLATFORM.search(urlparse(url).netloc):
                platform_ok = platform_ok or r          # keep, but prefer an own site
                return False
            if r["ok"]:
                rec.update(verdict="FOUND", url=r.get("final") or url, source=source)
                rec["_html"] = r.get("_html", "")
                return True
            return False

        found = False
        if g.get("url") and "eric" not in rec["steps_run"]:
            rec["steps_run"].append("eric")
            found = attempt(g["url"].strip(), "eric")
        if not found and "github" not in rec["steps_run"]:
            rec["steps_run"].append("github")
            from find_calendars import search
            hits = {}
            for q in queries(name, g.get("type", "")):
                h, err = search(q)
                hits[q] = h
                rec.setdefault("queries", []).append({"q": q, "hits": h[:6], "error": err})
            order, _ = rank(hits, name)
            for u in order[:3]:
                if attempt(u, "github"):
                    found = True; break
        if not found and "searxng" not in rec["steps_run"]:
            rec["steps_run"].append("searxng")
            hits = {}
            for q in queries(name, g.get("type", "")):
                h, err = searx(q)
                hits[q] = h
                rec.setdefault("queries", []).append({"q": q, "engine": "searxng", "hits": h[:6], "error": err})
            order, _ = rank(hits, name)
            for u in order[:3]:
                if attempt(u, "searxng"):
                    found = True; break
        for c in g.get("candidates", []):
            if found:
                break
            src = c.get("source", "chat")
            if src not in rec["steps_run"]:
                rec["steps_run"].append(src)
            found = attempt(c["url"].strip(), src)
        for t in rec["tried"]:
            t.pop("_html", None) if t is not None and t.get("_html") == "" else None
        if not found and platform_ok:
            rec.update(verdict="FOUND", url=platform_ok.get("final") or platform_ok["url"], source=platform_ok["source"],
                       note="organizer page on a platform; no own site passed")
            found = True
        if not found:
            nxt = "chat" if "chat" not in rec["steps_run"] else "eric"
            rec.update(verdict="NOT_FOUND", url="", next_step=nxt)
        for k in ("list", "type"):
            if g.get(k):
                rec[k] = g[k]
        html = rec.pop("_html", "") or next((t.get("_html", "") for t in rec["tried"] if t.get("ok")), "")
        for t in rec["tried"]:
            t.pop("_html", None)
        if rec.get("verdict") == "FOUND" and html:     # landed on a parent's site? use the group's own page
            r, sub_html = own_page(rec["url"], html, name, br, log)
            if r:
                rec["program_of"] = rec["url"]
                rec["url"] = r.get("final") or r["url"]
                r.pop("_html", None); r["source"] = "own page"
                rec["tried"].append(r)
                html = sub_html
        if rec.get("verdict") == "FOUND" and (html or rec.get("url")) and g.get("sort", True):
            import sort_site                          # which list: labels, then home + About, then keywords
            try:
                if not html:
                    html = ob.fetch(rec["url"])["html"]
                rec["sort"] = sort_site.classify(html, rec["url"], name, g.get("list", "") if g.get("list_is_hint", True) else "")
                log(f"    sort: {rec['sort']['decided'] or 'needs a read'} ({rec['sort']['by'] or rec['sort']['why'][:80]})")
            except Exception as e:
                rec["sort"] = {"decided": "", "needs_read": True, "why": f"sort error: {type(e).__name__}: {e}"[:200]}
        rec["checked"] = datetime.now(ob.TZ).strftime("%Y-%m-%d %H:%M")
        json.dump(rec, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        log(f"   -> {rec['verdict']} {rec.get('url', '')} via {rec.get('source', rec.get('next_step', ''))}")
        summary[rec["verdict"]] = summary.get(rec["verdict"], 0) + 1
    return summary
