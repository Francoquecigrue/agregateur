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


for handle in ("@Mediapart", "@BlastInfo"):
    page = get(f"https://www.youtube.com/{handle}")
    m = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', page)
    print(handle, "canonique →", m and m.group(1))
    if m:
        essai(handle, f"https://www.youtube.com/feeds/videos.xml?channel_id={m.group(1)}")

for tag in ("faky", "fake-news", "decrypte", "desinformation", "fact-checking", "vrai-ou-faux"):
    essai("rtbf " + tag, f"https://rss.rtbf.be/article/rss/highlight_rtbf_{tag}.xml")
