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
from feeds import ALWAYS_PAYING, FEEDS, GROUPS

OUT = Path(__file__).with_name("public")
TEMPLATE = Path(__file__).with_name("templates") / "site.html"
MAX_ARTICLES = 900
PER_FEED = 40  # pour qu'un média très prolifique n'écrase pas les autres

# Thèmes communs aux trois médias, déduits de la rubrique du flux puis des catégories de l'article.
THEMES = [
    ("France", ("france", "politique française", "assemblée", "élysée", "société française")),
    ("Belgique", ("belgique", "politique belge", "régions", "regions", "bruxelles",
                  "wallonie", "flandre", "judiciaire", "mobilit", "enseignement", "brabant", "liège",
                  "hainaut", "namur")),
    ("Monde", ("monde", "international", "europe", "union europ", "ukraine", "moyen-orient", "amérique",
               "asie", "afrique", "océanie", "présidentielle", "midterms")),
    ("Économie", ("économie", "economie", "entreprise", "conjoncture", "finances", "placements",
                  "immobilier", "consommation", "emploi", "énergie", "digital")),
    ("Culture", ("culture", "cinéma", "musique", "livres", "arts", "scènes", "télé", "séries", "films",
                 "médias", "classique", "la premiere")),
    ("Sport", ("sport", "football", "tennis", "cyclisme", "golf", "hockey", "moteurs")),
    ("Planète & sciences", ("planète", "environnement", "santé", "sciences", "climat", "meteo", "météo")),
    ("Société", ("société", "societe", "lifestyle", "magazine")),
    ("Opinions", ("opinion", "edito", "débat", "chronique", "entretien")),
]
GENERIC_SECTIONS = {"général", "info", "dernière minute", "à la une"}


BELGIAN = {"La Libre", "Le Soir", "RTBF"}


def theme(section, tags, source=""):
    candidates = [] if section.lower() in GENERIC_SECTIONS else [section]
    candidates += [t.get("term") or "" for t in tags or []]
    for text in candidates:
        low = text.lower()
        for name, keywords in THEMES:
            if any(k in low for k in keywords):
                return name
        if "politique" in low:  # « Politique » seul : politique nationale du média
            return "Belgique" if source in BELGIAN else "France"
    return "Autres"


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
        for e in d.entries[:PER_FEED]:
            link = (e.get("link") or "").strip()
            title = (e.get("title") or "").strip()
            if not link or not title:
                continue
            access = "paying" if source in ALWAYS_PAYING else access_level(e)
            if link in articles:  # même article dans deux flux : garder l'info la plus restrictive
                if access != "free":
                    articles[link]["a"] = access
                continue
            articles[link] = {
                "l": link, "t": html.unescape(title), "r": clean_summary(e.get("summary")),
                "s": source, "c": section, "a": access, "d": published_ts(e) or now,
                "i": image_url(e), "th": theme(section, e.get("tags"), source),
            }
    items = sorted(articles.values(), key=lambda a: a["d"], reverse=True)[:MAX_ARTICLES]
    present = {a["th"] for a in items}
    themes = [t for t, _ in THEMES if t in present] + (["Autres"] if "Autres" in present else [])
    return {"generated": now, "articles": items, "errors": errors,
            "sources": list(dict.fromkeys(f[0] for f in FEEDS)), "themes": themes,
            "groups": [{"name": n, "sources": m} for n, m in GROUPS]}


def main():
    socket.setdefaulttimeout(TIMEOUT)
    data = collect()
    OUT.mkdir(exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", payload)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (OUT / "manifest.webmanifest").write_text(json.dumps({
        "name": "Actualités", "short_name": "Actualités", "start_url": "./",
        "display": "standalone", "background_color": "#fafaf9", "theme_color": "#fafaf9",
    }), encoding="utf-8")
    print(f"{len(data['articles'])} articles, {len(data['errors'])} flux en erreur")
    counts = {}
    for a in data["articles"]:
        counts[a["th"]] = counts.get(a["th"], 0) + 1
    print("Thèmes :", ", ".join(f"{t} {counts[t]}" for t in data["themes"]))
    for e in data["errors"]:
        print(f"  ERREUR {e['source']} / {e['section']} : {e['message']}")


if __name__ == "__main__":
    main()
