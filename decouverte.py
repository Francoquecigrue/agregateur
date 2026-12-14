"""Découverte ponctuelle d'adresses de flux de podcasts."""
import re
import urllib.request
import feedparser

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def essai(nom, url):
    d = feedparser.parse(url, agent=UA)
    e = d.entries[0] if d.entries else {}
    print(f"  {nom}: {url} -> {getattr(d, 'status', '?')} {len(d.entries)} entrées, dernière {e.get('published', '-')}",
          "| image:", bool(e.get("image")), "| audio:", [l.get("href")[:60] for l in e.get("links", []) if l.get("rel") == "enclosure"][:1])


for page_url in ("https://www.radiofrance.fr/franceculture/podcasts/lsd-la-serie-documentaire",
                 "https://www.radiofrance.fr/franceinter/podcasts/le-code-a-change"):
    try:
        req = urllib.request.Request(page_url, headers={"User-Agent": UA})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        for l in sorted(set(re.findall(r'https://radiofrance-podcast\.net/[^"\'\s<>]+\.xml', page))):
            essai(page_url.rsplit("/", 1)[-1], l)
    except Exception as exc:
        print(page_url, "erreur", str(exc)[:100])
essai("Une invention sans avenir", "https://feeds.acast.com/public/shows/60adfcede5902e0012012734")
essai("Parasite", "https://anchor.fm/s/f38a04dc/podcast/rss")
