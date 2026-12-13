"""Flux « reconstruits » pour les médias qui ne publient pas de flux RSS.

On ne reprend que ce qu'un flux RSS donnerait : titre, lien, date, chapô public et image
de partage, lus dans les métadonnées publiques de la page (balises og:/JSON-LD), jamais
le corps de l'article. robots.txt est respecté, et le nombre de requêtes est limité
(quelques nouvelles pages par site et par collecte, avec une pause entre deux requêtes).

Ces flux cassent quand un site change sa mise en page : le diagnostic les signale.

    python reconstruit.py     # diagnostic : liens trouvés et métadonnées lues pour chaque site
"""

import html
import json
import re
import time
import urllib.request
import urllib.robotparser
from calendar import timegm
from email.utils import parsedate_tz, mktime_tz
from urllib.parse import urljoin, urlparse

UA = "AgregateurPerso/0.1 (lecteur RSS personnel ; titres et liens uniquement)"
TIMEOUT = 20
PAUSE = 1.5          # secondes entre deux requêtes vers un même site
NEW_PER_RUN = 8      # nouvelles pages d'article lues par site et par collecte
KEEP_LINKS = 25      # liens gardés par site

# (média, rubrique, page de liste, motif des liens d'article ou None pour l'heuristique)
# Testés le 13/12/2026 et écartés : Het Nieuwsblad, De Tijd, AP (refusent les robots, HTTP 403),
# Le Média et Belga (pages construites en JavaScript, sans liens ni métadonnées lisibles).
SITES = [
    ("Apache", "Nieuws", "https://www.apache.be/", r"/\d{4}/\d{2}/\d{2}/[a-z0-9-]+$"),
    ("MO*", "Nieuws", "https://www.mo.be/", r"^https://www\.mo\.be/(analyse|interview|reportage|essay|column|nieuws|artikel)/[^/]+$"),
    ("Investigate Europe", "Général", "https://www.investigate-europe.eu/", r"^https://www\.investigate-europe\.eu/posts/[^/]+$"),
]

EXCLUDE = re.compile(r"/(tag|tags|auteur|author|authors|category|categorie|rubriek|page|login|"
                     r"abonnement|abonneren|subscribe|account|search|zoeken|contact|"
                     r"privacy|cookie|newsletter|podcasts?|videos?)(/|$)", re.I)


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "fr,nl,en"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read(2_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")


_robots = {}


def allowed(url):
    root = "{0.scheme}://{0.netloc}".format(urlparse(url))
    if root not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            rp.parse(_get(root + "/robots.txt").splitlines())
        except Exception:
            rp = None  # pas de robots.txt lisible : on suit les règles par défaut (autorisé)
        _robots[root] = rp
    rp = _robots[root]
    return rp is None or rp.can_fetch(UA, url)


def article_links(page_url, page, pattern):
    host = urlparse(page_url).netloc.removeprefix("www.")
    seen, links = set(), []
    for href in re.findall(r'href="([^"#]+)"', page):
        url = urljoin(page_url, html.unescape(href)).split("?")[0]
        p = urlparse(url)
        if p.scheme not in ("http", "https") or p.netloc.removeprefix("www.") != host:
            continue
        if EXCLUDE.search(p.path) or url in seen:
            continue
        if pattern:
            ok = re.search(pattern, url)
        else:  # heuristique : un « slug » d'article (plusieurs mots séparés par des tirets)
            last = p.path.rstrip("/").rsplit("/", 1)[-1]
            ok = last.count("-") >= 3 and len(last) >= 20
        if ok:
            seen.add(url)
            links.append(url)
    return links[:KEEP_LINKS]


def _meta(page, *names):
    for name in names:
        m = re.search(r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]*>' % re.escape(name), page, re.I)
        if m:
            c = re.search(r'content=["\']([^"\']*)["\']', m.group(0), re.I)
            if c and c.group(1).strip():
                return html.unescape(c.group(1).strip())
    return None


def _jsonld(page):
    out = {}
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except Exception:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for it in items:
            if isinstance(it, dict) and ("datePublished" in it or "isAccessibleForFree" in it):
                out.setdefault("date", it.get("datePublished"))
                if "isAccessibleForFree" in it:
                    out["free"] = str(it["isAccessibleForFree"]).lower() not in ("false", "0")
    return out


def parse_date(value):
    if not value:
        return None
    value = value.strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?", value)
    if m:
        y, mo, d, h, mi, s, tz = m.groups()
        ts = timegm((int(y), int(mo), int(d), int(h), int(mi), int(s or 0)))
        if tz and tz != "Z":
            sign = 1 if tz[0] == "+" else -1
            tz = tz[1:].replace(":", "")
            ts -= sign * (int(tz[:2]) * 3600 + int(tz[2:]) * 60)
        return ts
    t = parsedate_tz(value)
    return mktime_tz(t) if t else None


def read_article(url):
    page = _get(url)
    ld = _jsonld(page)
    title = _meta(page, "og:title", "twitter:title")
    if not title:
        m = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
        title = html.unescape(m.group(1).strip()) if m else None
    date = parse_date(_meta(page, "article:published_time", "og:published_time", "date",
                             "publish-date", "parsely-pub-date") or ld.get("date"))
    if not date:  # date dans l'adresse (/2026/12/13/…), à midi faute de mieux
        m = re.search(r"/(\d{4})/(\d{2})/(\d{2})/", url)
        if m:
            date = timegm((int(m.group(1)), int(m.group(2)), int(m.group(3)), 11, 0, 0))
    return {
        "t": title,
        "r": _meta(page, "og:description", "description", "twitter:description") or "",
        "i": _meta(page, "og:image", "twitter:image"),
        "d": date,
        "a": "paying" if ld.get("free") is False else "free",
    }


def collect_site(name, section, url, pattern, cache, log=print):
    """Renvoie les articles du site ; `cache` (lien -> métadonnées) évite de relire les pages."""
    if not allowed(url):
        log(f"  {name} : robots.txt interdit la page {url}, site ignoré")
        return []
    links = article_links(url, _get(url), pattern)
    fresh = [l for l in links if l not in cache and allowed(l)][:NEW_PER_RUN]
    for link in fresh:
        time.sleep(PAUSE)
        try:
            cache[link] = read_article(link)
        except Exception as exc:
            cache[link] = {"erreur": str(exc)[:100]}
    now = int(time.time())
    out = []
    for link in links:
        m = cache.get(link)
        if not m or not m.get("t") or "erreur" in m:
            continue
        m.setdefault("vu", now)  # première fois qu'on voit l'article, si la page n'a pas de date
        titre = re.sub(rf"\s+[–|-]\s+{re.escape(name)}\s*$", "", m["t"])  # « Titre – MO* »
        out.append({"l": link, "t": titre, "r": m.get("r") or "", "i": m.get("i"),
                    "d": m.get("d") or m["vu"], "a": m.get("a", "free"),
                    "s": name, "c": section, "rb": 1})
    log(f"  {name} : {len(links)} liens, {len(fresh)} pages lues, {len(out)} articles")
    return out


if __name__ == "__main__":
    import socket
    import sys
    socket.setdefaulttimeout(TIMEOUT)
    for name, section, url, pattern in SITES:
        print(f"\n{name} — {url}")
        try:
            if not allowed(url):
                print("  robots.txt : page de liste interdite")
                continue
            links = article_links(url, _get(url), pattern)
            print(f"  {len(links)} liens d'article trouvés")
            if len(sys.argv) > 1:
                page = _get(url)
                print("  Liens du site :", sorted(set(re.findall(r'href="(/[^"#?]{8,})"', page)))[:60])
            for l in links[:5]:
                print("   ", l, "" if allowed(l) else "(interdit par robots.txt)")
            if links:
                time.sleep(PAUSE)
                m = read_article(links[0])
                print("  Premier article :", json.dumps(m, ensure_ascii=False)[:400])
        except Exception as exc:
            print(f"  ERREUR : {str(exc)[:200]}")
