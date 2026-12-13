"""Génère une page statique (public/index.html) à partir des flux.

    python build_site.py

Utilisé par GitHub Actions pour la version en ligne. La page est autonome :
filtres et état « lu » fonctionnent dans le navigateur (mémorisés sur le téléphone).
"""

import html
import json
import socket
import time
from pathlib import Path

import feedparser

from collecte import TIMEOUT, USER_AGENT, access_level, clean_summary, image_url, published_ts
from feeds import FEEDS

OUT = Path(__file__).with_name("public")
TEMPLATE = Path(__file__).with_name("templates") / "site.html"
MAX_ARTICLES = 400


def collect():
    now = int(time.time())
    articles, errors = {}, []
    for source, section, url in FEEDS:
        try:
            d = feedparser.parse(url, agent=USER_AGENT, request_headers={"Accept-Language": "fr"})
            status = getattr(d, "status", None)
            if (status and status >= 400) or not d.entries:
                raise RuntimeError(f"HTTP {status}" if status else "aucun article")
        except Exception as exc:
            errors.append({"source": source, "section": section, "message": str(exc)[:150]})
            continue
        for e in d.entries:
            link = (e.get("link") or "").strip()
            title = (e.get("title") or "").strip()
            if not link or not title:
                continue
            access = access_level(e)
            if link in articles:  # même article dans deux flux : garder l'info la plus restrictive
                if access != "free":
                    articles[link]["a"] = access
                continue
            articles[link] = {
                "l": link, "t": html.unescape(title), "r": clean_summary(e.get("summary")),
                "s": source, "c": section, "a": access, "d": published_ts(e) or now,
                "i": image_url(e),
            }
    items = sorted(articles.values(), key=lambda a: a["d"], reverse=True)[:MAX_ARTICLES]
    return {"generated": now, "articles": items, "errors": errors,
            "sources": sorted({f[0] for f in FEEDS})}


def main():
    socket.setdefaulttimeout(TIMEOUT)
    data = collect()
    OUT.mkdir(exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", payload)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "manifest.webmanifest").write_text(json.dumps({
        "name": "Actualités", "short_name": "Actualités", "start_url": "./",
        "display": "standalone", "background_color": "#fafaf9", "theme_color": "#fafaf9",
    }), encoding="utf-8")
    print(f"{len(data['articles'])} articles, {len(data['errors'])} flux en erreur")
    for e in data["errors"]:
        print(f"  ERREUR {e['source']} / {e['section']} : {e['message']}")


if __name__ == "__main__":
    main()
