#!/usr/bin/env python3
"""trial_tools.py: helpers for the event-page finding trials (Eric, Nov 30). Queue mode "trial" in onboard.py.

Nothing here tags a row or touches the Sheet. Output: onboard/trial/<id>.json only.

queue.json:
  {"id": "...", "mode": "trial",
   "read":   [{"url": "...", "browser": false}],          # page text + every link (menu/footer marked), or sitemap <loc> list
   "quotes": [{"n": 1, "url": "...", "quote": "..."}],   # is this exact string on the live page?
   "prove":  [{"name": "...", "url": "...", "list": "jewish",          # onboarding Steps 1-3; receipt only
               "event_page": "...", "walk_path": ["homepage", "Events"]}]}  # optional: the site walk's page, used as is
"""
import difflib, json, os, re, signal, time, traceback
from urllib.parse import urljoin

import onboard
from onboard import fetch, stealth_fetch, visible_text, _soup

OUT = os.path.join("onboard", "trial")
TEXT_CAP = 20000
LINK_CAP = 400


def _get(url, br, force_browser=False):
    """Plain fetch, then stealth, then browser. Returns (html, status, final, how, error)."""
    tried = []
    if not force_browser:
        r = fetch(url)
        tried.append(f"plain {r['status']}{' blocked' if r['blocked'] else ''}")
        txt = visible_text(r["html"]) if r["html"] else ""
        if r["html"] and not r["blocked"] and (r["status"] or 200) < 400 and (len(txt) > 300 or _is_xml(r["html"]) or _fixed(url)):
            return r["html"], r["status"], r["final"], "plain", "; ".join(tried)
        if _fixed(url):                       # sitemap / robots: plain fetch only, a 404 is an answer
            return "", r["status"], url, "none", "; ".join(tried)
        s = stealth_fetch(url)
        tried.append(f"stealth {s.get('status')}{' blocked' if s.get('blocked') else ''} {s.get('error', '')[:80]}")
        if s.get("html") and not s.get("blocked") and len(visible_text(s["html"])) > 300:
            return s["html"], s.get("status"), url, "stealth", "; ".join(tried)
    b = br.render(url)
    tried.append(f"browser {b.get('status')}{' blocked' if b.get('blocked') else ''} {b.get('error', '')[:80]}")
    if b.get("html") and not b.get("blocked"):
        return b["html"], b.get("status"), b.get("final", url), "browser", "; ".join(tried)
    return "", None, url, "none", "; ".join(tried)


def _fixed(url):
    return bool(re.search(r"(sitemap[^/]*\.xml|robots\.txt)$", url.split("?")[0]))


def _is_xml(html):
    h = (html or "").lstrip()[:300].lower()
    return h.startswith("<?xml") or "<urlset" in h or "<sitemapindex" in h


def read(url, br, force_browser=False):
    html, status, final, how, tried = _get(url, br, force_browser)
    rec = {"url": url, "final": final, "status": status, "how": how, "tried": tried}
    if not html:
        return rec | {"ok": False}
    if _is_xml(html) or "<loc>" in html[:5000]:
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", html)
        return rec | {"ok": True, "kind": "sitemap", "locs": locs[:2000], "n_locs": len(locs)}
    if url.endswith("robots.txt"):
        return rec | {"ok": True, "kind": "robots", "text": html[:5000]}
    s = _soup(html)
    title = (s.title.get_text(" ", strip=True) if s.title else "")[:200]
    links, seen = [], set()
    for a in s.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        u = urljoin(final or url, href)
        t = re.sub(r"\s+", " ", a.get_text(" ", strip=True))[:120] or (a.get("aria-label") or a.get("title") or "")[:120]
        region = "body"
        for p in a.parents:
            if p.name in ("nav", "header", "footer"):
                region = p.name
                break
            cls = " ".join(p.get("class") or []) + " " + (p.get("id") or "")
            if re.search(r"\b(menu|nav)", cls, re.I):
                region = "nav"
                break
        if (t, u) in seen:
            continue
        seen.add((t, u))
        links.append({"text": t, "url": u, "region": region})
    frames = [urljoin(final or url, f.get("src")) for f in s.find_all("iframe") if f.get("src")]
    text = visible_text(html)
    return rec | {"ok": True, "kind": "page", "title": title, "text": text[:TEXT_CAP], "text_len": len(text),
                  "links": links[:LINK_CAP], "n_links": len(links), "iframes": frames[:10]}


def _norm(s, loose=False):
    s = (s or "").replace(" ", " ")
    s = s.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"}))
    s = re.sub(r"\s+", " ", s).strip()
    if loose:
        s = re.sub(r"[^a-z0-9 ]+", "", s.lower())
        s = re.sub(r"\s+", " ", s).strip()
    return s


def check_quotes(items, br, log):
    cache, out = {}, []
    for it in items:
        u = it["url"]
        if u not in cache:
            html, status, final, how, tried = _get(u, br, it.get("browser", False))
            cache[u] = (visible_text(html) if html else "", html, how, tried, status)
        text, html, how, tried, status = cache[u]
        q = it["quote"]
        if not text:
            res = "PAGE NOT READ"
            best = ""
        elif _norm(q) in _norm(text):
            res, best = "EXACT", _norm(q)
        elif _norm(q, True) in _norm(text, True):
            res, best = "SAME WORDS (punctuation or case differs)", ""
        elif _norm(q) in _norm(html or ""):
            res, best = "IN HTML ONLY (not visible text)", ""
        else:
            a, b = _norm(q, True), _norm(text, True)
            m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
            res = f"NOT FOUND (longest shared run {m.size} of {len(a)} chars)"
            best = b[max(0, m.b - 60): m.b + m.size + 60]
        out.append({"n": it.get("n"), "url": u, "quote": q, "result": res, "nearest": best[:240], "how": how, "status": status, "tried": tried})
        log(f"quote {it.get('n')}: {res}")
    return out


def prove(items, br, log):
    out = []
    for it in items:
        row = {"row": "trial", "name": it["name"], "url": it["url"], "method": "none", "feed_url": "", "status": "",
               "category": it.get("category", ""), "event_page": it.get("event_page", ""), "walk_path": it.get("walk_path", [])}
        def _alarm(*_):
            raise TimeoutError(f"org took over {onboard.HARD_CAP}s")
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(onboard.HARD_CAP)
        try:
            rec = onboard.onboard_one(it.get("list", "trial"), row, br, log)
        except Exception as e:
            rec = {"name": it["name"], "org_url": it["url"], "verdict": "ERROR", "why": f"{type(e).__name__}: {e}"[:300],
                   "trace": traceback.format_exc()[-1200:]}
            if isinstance(e, TimeoutError):
                br.close(); br.__init__()
        finally:
            signal.alarm(0)
        log(f"prove {it['name']}: {rec.get('verdict')} {rec.get('method', '')} {rec.get('upcoming', '')} | {rec.get('why', '')}")
        out.append(rec)
    return out


def run(q, br, log):
    t0 = time.time()
    res = {"id": q.get("id", ""), "started": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())}
    res["read"] = []
    for it in q.get("read", []):
        try:
            r = read(it["url"], br, it.get("browser", False))
        except Exception as e:
            r = {"url": it["url"], "ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
        log(f"read {it['url']}: {r.get('how')} {r.get('status')} {r.get('kind', '')} links={r.get('n_links', r.get('n_locs', ''))}")
        res["read"].append(r)
    res["quotes"] = check_quotes(q.get("quotes", []), br, log) if q.get("quotes") else []
    res["prove"] = prove(q.get("prove", []), br, log) if q.get("prove") else []
    res["seconds"] = round(time.time() - t0)
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, re.sub(r"[^A-Za-z0-9_-]+", "-", q.get("id", "trial")) + ".json"), "w",
                        encoding="utf-8"), indent=1, ensure_ascii=False)
    counts = {}
    for r in res["prove"]:
        counts[r.get("verdict")] = counts.get(r.get("verdict"), 0) + 1
    return {"read": len(res["read"]), "quotes": len(res["quotes"]), "prove": counts}
