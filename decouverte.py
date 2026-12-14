"""Découverte ponctuelle d'adresses de flux (chaînes YouTube, podcasts, fact-checking)."""
import re
import urllib.request
import feedparser

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "fr", "Cookie": "CONSENT=YES+1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def essai(nom, url):
    d = feedparser.parse(url, agent=UA)
    last = d.entries[0].get("published", "?") if d.entries else "-"
    print(f"  {nom}: {url} -> {getattr(d, 'status', '?')} {len(d.entries)} entrées, dernière {last}")
    if d.entries:
        e = d.entries[0]
        print("     ex:", e.get("title", "")[:90], "| image:", bool(e.get("media_thumbnail") or e.get("image")),
              "| enclosure:", [l.get("type") for l in e.get("links", []) if l.get("rel") == "enclosure"][:1])


for handle in ("@BlastInfo", "@blast_info", "@Mediapart", "@mediapart"):
    try:
        page = get(f"https://www.youtube.com/{handle}")
        ids = re.findall(r'"(?:channelId|externalId)":"(UC[\w-]{22})"', page)
        cid = max(set(ids), key=ids.count) if ids else None
        print(handle, "→", cid, re.search(r'<title>(.*?)</title>', page).group(1) if "<title>" in page else "")
        if cid:
            essai(handle, f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}")
    except Exception as exc:
        print(handle, "erreur", str(exc)[:100])

for page_url in ("https://www.radiofrance.fr/franceinter/podcasts/affaires-sensibles",
                 "https://www.radiofrance.fr/franceculture/podcasts/les-pieds-sur-terre",
                 "https://factuel.afp.com/", "https://www.lemonde.fr/les-decodeurs/",
                 "https://www.rtbf.be/dossier/faky-fact-checking", "https://www.rtbf.be/article/le-flux-rss-mode-d-emploi-3266"):
    try:
        page = get(page_url)
        liens = set(re.findall(r'https?://[^"\'\s<>]*(?:\.xml|/rss[^"\'\s<>]*|/feed[^"\'\s<>]*)', page))
        print("\n", page_url, "→", sorted(liens)[:15])
        for l in sorted(liens)[:6]:
            if "podcast" in l or "rss" in l or "feed" in l:
                essai("  ", l)
    except Exception as exc:
        print(page_url, "erreur", str(exc)[:100])

for u in ("https://www.lemonde.fr/les-decodeurs/rss_full.xml", "https://factuel.afp.com/rss.xml", "https://factuel.afp.com/feed",
          "https://factuel.afp.com/list/all/all/all/38/rss"):
    essai("direct", u)
