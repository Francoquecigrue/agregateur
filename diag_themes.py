"""Diagnostic ponctuel : pourquoi les articles flamands tombent dans « Autres »."""
import json, urllib.request
from collections import Counter
from urllib.parse import urlparse
import feedparser
from build_site import theme, SITE_URL, USER_AGENT
from feeds import FEEDS, LANGUAGES

req = urllib.request.Request(SITE_URL + "data.json", headers={"User-Agent": USER_AGENT})
data = json.load(urllib.request.urlopen(req, timeout=20))
tot, autres = Counter(), Counter()
for a in data["articles"]:
    tot[a["s"]] += 1
    autres[a["s"]] += a["th"] == "Autres"
print("== Part d'« Autres » par média (site publié) ==")
for s in sorted(tot, key=lambda s: -autres[s] / tot[s]):
    print(f"{s:28} {autres[s]:3}/{tot[s]:3}")
print("TOTAL", sum(autres.values()), "/", sum(tot.values()))

CANDIDATS = {
    "VRT NWS": ["https://www.vrt.be/vrtnws/nl.rss.articles.xml", "https://www.vrt.be/vrtnws/nl/rss/binnenland.xml"],
    "HLN": [f"https://www.hln.be/{r}/rss.xml" for r in ("binnenland", "buitenland", "sport", "economie", "showbizz", "wetenschap-planeet")],
    "De Morgen": [f"https://www.demorgen.be/{r}/rss.xml" for r in ("nieuws", "politiek", "buitenland", "sport", "cultuur-media", "economie", "meningen", "wetenschap")],
    "De Standaard": ["https://www.standaard.be/rss/section/binnenland", "https://www.standaard.be/binnenland/rss", "https://www.standaard.be/buitenland/rss", "https://www.standaard.be/sport/rss"],
    "Knack": ["https://www.knack.be/nieuws/belgie/feed/", "https://www.knack.be/nieuws/wereld/feed/"],
}
for source, section, url in FEEDS:
    if LANGUAGES.get(source) != "nl":
        continue
    d = feedparser.parse(url, agent=USER_AGENT)
    print(f"\n== {source} / {section} : {len(d.entries)} articles ==")
    chemins, cats = Counter(), Counter()
    for e in d.entries[:40]:
        p = [x for x in urlparse(e.get("link", "")).path.split("/") if x]
        chemins["/".join(p[:2]) if len(p) > 2 else (p[0] if p else "")] += 1
        for t in e.get("tags") or []:
            cats[t.get("term")] += 1
    print("chemins :", chemins.most_common(25))
    print("catégories :", cats.most_common(25))
    for e in d.entries[:12]:
        if source == "VRT NWS":
            print("   VRT", e.get("vrtns_nstag"), "|", e.get("vrtns_nslabeltag"), "|", e.get("title")[:60])
    for e in d.entries[:6]:
        print("  ", theme(section, e.get("tags"), source), "|", e.get("link"), "|", [t.get("term") for t in e.get("tags") or []][:4])
    print("clés :", sorted(d.entries[0].keys()) if d.entries else None)
for source, urls in {}.items():
    for u in urls:
        d = feedparser.parse(u, agent=USER_AGENT)
        print(f"candidat {source} {u} -> {getattr(d, 'status', '?')} {len(d.entries)}")
