"""Génère une page statique (public/index.html) à partir des flux.

    python build_site.py

Utilisé par GitHub Actions pour la version en ligne. La page est autonome :
filtres et état « lu » fonctionnent dans le navigateur (mémorisés sur le téléphone).
"""

import html
import json
import socket
import os
import shutil
import time
import urllib.request
from pathlib import Path

import feedparser

from collecte import TIMEOUT, USER_AGENT, access_level, clean_summary, image_url, published_ts
from feeds import ALWAYS_PAYING, FEEDS, FORMATS, GROUPS, HORS_FIL, LANGUAGES
import medias
from traduction import key as tkey, short_summary, translate_articles
from tendances import clusters
import reconstruit
import classement
import abonnements

OUT = Path(__file__).with_name("public")
TEMPLATE = Path(__file__).with_name("templates") / "site.html"
STATIC = Path(__file__).with_name("site_static")
MAX_ARTICLES = 900
HISTORY_DAYS = 7
# adresse du site publié : on y relit l'historique de la collecte précédente
SITE_URL = os.environ.get("SITE_URL", "https://francoquecigrue.github.io/agregateur/")
MIN_PER_SOURCE = 5  # derniers articles gardés pour chaque média, même anciens
PER_FEED = 40  # pour qu'un média très prolifique n'écrase pas les autres

# Thèmes communs aux trois médias, déduits de la rubrique du flux puis des catégories de l'article.
THEMES = [
    ("France", ("france", "politique française", "assemblée", "élysée", "société française")),
    ("Belgique", ("belgique", "politique belge", "binnenland", "belgië", "vlaanderen", "brussel", "régions", "regions", "bruxelles",
                  "wallonie", "flandre", "judiciaire", "mobilit", "enseignement", "brabant", "liège",
                  "hainaut", "namur")),
    ("Monde", ("monde", "international", "buitenland", "wereld", "europa", "europe", "union europ", "ukraine", "moyen-orient", "amérique",
               "asie", "afrique", "océanie", "présidentielle", "midterms")),
    ("Économie", ("économie", "economie", "financ", "entreprise", "conjoncture", "finances", "placements",
                  "immobilier", "consommation", "emploi", "énergie", "digital")),
    ("Culture", ("culture", "cultuur", "cinéma", "musique", "livres", "arts", "scènes", "télé", "séries", "films",
                 "médias", "classique", "la premiere")),
    ("Sport", ("sport", "football", "tennis", "cyclisme", "golf", "hockey", "moteurs")),
    ("Planète & sciences", ("planète", "environnement", "santé", "sciences", "wetenschap", "klimaat", "gezondheid", "climat", "meteo", "météo")),
    ("Société", ("société", "societe", "lifestyle", "magazine")),
    ("Opinions", ("opinion", "opinie", "edito", "débat", "chronique", "entretien")),
]
GENERIC_SECTIONS = {"général", "info", "dernière minute", "à la une", "nieuws"}
# rubriques larges : on préfère les catégories de l'article si elles sont plus précises
BROAD_SECTIONS = {"monde"}


BELGIAN = {"La Libre", "Le Soir", "RTBF", "VRT NWS", "De Standaard", "De Morgen", "HLN", "Knack", "Apache",
           "Alter Échos", "Daardaar", "Wilfried", "Médor", "Tchak", "DeWereldMorgen", "MO*"}


def theme(section, tags, source="", link=""):
    candidates = [] if section.lower() in GENERIC_SECTIONS else [section]
    terms = [t.get("term") or "" for t in tags or []]
    candidates += terms
    for text in candidates:
        low = text.lower()
        for name, keywords in THEMES:
            if any(k in low for k in keywords):
                return name
        if "politique" in low or "politiek" in low:  # « Politique » seul : politique nationale du média
            return "Belgique" if source in BELGIAN else "France"
    # rubrique lue dans l'adresse, puis catégories néerlandaises (presse flamande surtout)
    found = classement.par_adresse(link) or classement.par_categorie_nl(terms)
    if found == "Belgique" and source not in BELGIAN and "politi" in (link or ""):
        found = "France"
    return found or "Autres"


def reclasser(articles):
    """Dernier recours pour les « Autres » : mots-clés du titre et du résumé (français, et original traduit)."""
    n = 0
    for a in articles:
        if a["th"] != "Autres":
            continue
        th = classement.par_mots(a.get("r") or "", a.get("ro") or "", titre=f"{a['t']} {a.get('to') or ''}")
        if th == "Belgique" and a["s"] not in BELGIAN:
            th = None  # un média étranger qui parle de la Belgique : laisser tel quel
        if th:
            a["th"], n = th, n + 1
    return n


def tags_of(e):
    tags = list(e.get("tags") or [])
    if e.get("vrtns_nstag"):  # VRT NWS : rubrique dans une balise propre (Binnenland, Politiek, Duitsland…)
        tags.append({"term": e["vrtns_nstag"]})
    return tags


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
                "i": image_url(e), "th": theme(section, tags_of(e), source, link),
            }
            if FORMATS.get(source) == "podcast":  # fichier audio de l'épisode, pour le lecteur intégré
                audio = next((l.get("href") for l in e.get("links", []) if l.get("rel") == "enclosure"
                              and (l.get("type") or "").startswith("audio")), None)
                if audio and audio.startswith("https://"):
                    articles[link]["au"] = audio
    # médias sans flux RSS : flux reconstruit à partir des métadonnées publiques des pages
    rcache = load_published("reconstruit.json", {})
    for name, section, url, pattern in reconstruit.SITES:
        try:
            for a in reconstruit.collect_site(name, section, url, pattern, rcache):
                a["th"] = theme(section, [{"term": section}], name, a["l"])
                articles.setdefault(a["l"], a)
        except Exception as exc:
            errors.append({"source": name, "section": section, "message": f"flux reconstruit : {str(exc)[:120]}"})
    keep = {a["l"] for a in articles.values()}
    rcache = {k: v for k, v in rcache.items() if k in keep or v.get("vu", 0) > now - 7 * 86400}
    ordered = sorted(articles.values(), key=lambda a: a["d"], reverse=True)
    observes = [a for a in ordered if a["s"] in HORS_FIL]  # hors plafond, pour ne pas évincer les autres
    ordered = [a for a in ordered if a["s"] not in HORS_FIL]
    items = ordered[:MAX_ARTICLES]
    # les médias qui publient peu gardent au moins leurs derniers articles, même s'ils sont plus anciens
    kept, count = {a["l"] for a in items}, {}
    for a in items:
        count[a["s"]] = count.get(a["s"], 0) + 1
    for a in ordered[MAX_ARTICLES:]:
        if count.get(a["s"], 0) < MIN_PER_SOURCE and a["l"] not in kept:
            items.append(a)
            count[a["s"]] = count.get(a["s"], 0) + 1
    items += observes
    items.sort(key=lambda a: a["d"], reverse=True)
    present = {a["th"] for a in items}
    themes = [t for t, _ in THEMES if t in present] + (["Autres"] if "Autres" in present else [])
    return {"generated": now, "articles": items, "errors": errors, "_rcache": rcache,
            "sources": list(dict.fromkeys([f[0] for f in FEEDS] + [s[0] for s in reconstruit.SITES])), "themes": themes,
            "groups": [{"name": n, "sources": m} for n, m in GROUPS if m],
            "langues": LANGUAGES, "observatoire": HORS_FIL, "formats": FORMATS,
            "medias": medias.fiches(dict.fromkeys([f[0] for f in FEEDS] + [s[0] for s in reconstruit.SITES]))}


def load_published(name, default):
    """Relit un fichier publié par la collecte précédente (historique, traductions)."""
    try:
        req = urllib.request.Request(SITE_URL + name, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as exc:
        print(f"{name} indisponible ({exc}), on repart de zéro")
        return default


CACHE_MAX = 8000


def merge_history(history, articles, now):
    """Garde 7 jours d'articles (sans résumé) pour les tendances de la semaine."""
    by_link = {a["l"]: a for a in history if a.get("d", 0) >= now - HISTORY_DAYS * 86400}
    for a in by_link.values():
        a["t"] = (a.get("t") or "").replace("▁", " ")  # nettoyage d'anciennes traductions
    for a in articles:
        by_link[a["l"]] = {k: a.get(k) for k in ("l", "t", "s", "d", "i", "a", "th", "to", "tr")}
    return sorted(by_link.values(), key=lambda a: a["d"], reverse=True)


def main():
    socket.setdefaulttimeout(TIMEOUT)
    try:  # chaînes et podcasts ajoutés depuis le site
        acache, aerreurs, data_abos = abonnements.charger(load_published("abonnements.json", {}))
    except Exception as exc:
        print(f"Abonnements ignorés : {exc!r}")
        acache, aerreurs, data_abos = {}, [], []
    data = collect()
    data["errors"] = aerreurs + data["errors"]
    data["abonnements"] = data_abos
    now = data["generated"]
    rcache = data.pop("_rcache", {})
    cache = load_published("traductions.json", {})
    before = len(cache)
    try:
        n = translate_articles(data["articles"], LANGUAGES, cache)
        print(f"Traduction : {n} articles, {len(cache) - before} nouveaux textes traduits")
    except Exception as exc:  # une panne de traduction ne doit pas bloquer le site
        import traceback
        print(f"Traduction impossible : {exc!r}")
        traceback.print_exc()
    autres = sum(a["th"] == "Autres" for a in data["articles"])
    print(f"Reclassés par mots-clés : {reclasser(data['articles'])} sur {autres} « Autres »")
    present = {a["th"] for a in data["articles"]}
    data["themes"] = [t for t, _ in THEMES if t in present] + (["Autres"] if "Autres" in present else [])
    used = {tkey(t) for a in data["articles"] if a.get("tr") for t in (a["to"], short_summary(a.get("ro") or "")) if t}
    cache = {**{k: v for k, v in cache.items() if k not in used}, **{k: cache[k] for k in used if k in cache}}
    cache = dict(list(cache.items())[-CACHE_MAX:])
    history = merge_history(load_published("historique.json", []), data["articles"], now)
    suivis = [a for a in history if a["s"] not in HORS_FIL]  # tendances sans observatoire, vidéos ni podcasts
    resumes = {a["l"]: a.get("r") or "" for a in data["articles"]}  # l'historique ne garde pas les résumés
    data["tendances"] = clusters(suivis, now - 36 * 3600, now, resumes=resumes)[:15]
    data["semaine"] = clusters(suivis, now - HISTORY_DAYS * 86400, now, half_life=4 * 86400, resumes=resumes)[:15]
    # mêmes tendances, calculées séparément pour chaque zone (thème de l'article)
    data["zones"] = {}
    # zone = thème de l'article, ou origine du média quand l'article ne parle pas d'un autre pays
    origine = {"Belgique": {m for n, ms in GROUPS if n in ("Presse belge", "Presse flamande", "Indépendants belges") for m in ms},
               "France": {m for n, ms in GROUPS if n in ("Presse française", "Indépendants français") for m in ms}}
    for zone in ("Belgique", "France", "Monde"):
        autres = {"Monde", "Belgique", "France"} - {zone}
        z = [a for a in suivis if a.get("th") == zone
             or (a["s"] in origine.get(zone, ()) and a.get("th") not in autres)]
        data["zones"][zone] = {"jour": clusters(z, now - 36 * 3600, now, resumes=resumes)[:12],
                               "semaine": clusters(z, now - HISTORY_DAYS * 86400, now, half_life=4 * 86400, resumes=resumes)[:12]}
    data["historique_jours"] = min(HISTORY_DAYS, round((now - min(a["d"] for a in history)) / 86400, 1)) if history else 0
    OUT.mkdir(exist_ok=True)
    (OUT / "historique.json").write_text(json.dumps(history, ensure_ascii=False), encoding="utf-8")
    (OUT / "traductions.json").write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    (OUT / "abonnements.json").write_text(json.dumps(acache, ensure_ascii=False), encoding="utf-8")
    (OUT / "reconstruit.json").write_text(json.dumps(rcache, ensure_ascii=False), encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", payload)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (OUT / "manifest.webmanifest").write_text(json.dumps({
        "name": "Actualités", "short_name": "Actualités", "lang": "fr",
        "description": "Agrégateur d'actualités personnel",
        "id": "./", "start_url": "./", "scope": "./",
        "display": "standalone", "background_color": "#fafaf9", "theme_color": "#fafaf9",
        "icons": [
            {"src": "icone-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
            {"src": "icone-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
        ],
    }, ensure_ascii=False), encoding="utf-8")
    for f in STATIC.iterdir():  # icônes et service worker
        shutil.copy(f, OUT / f.name)
    print(f"{len(data['articles'])} articles, {len(data['errors'])} flux en erreur")
    counts = {}
    for a in data["articles"]:
        counts[a["th"]] = counts.get(a["th"], 0) + 1
    print("Thèmes :", ", ".join(f"{t} {counts[t]}" for t in data["themes"]))
    par_source = {}
    for a in data["articles"]:
        n, tot = par_source.get(a["s"], (0, 0))
        par_source[a["s"]] = (n + (a["th"] == "Autres"), tot + 1)
    print("Autres par média :", ", ".join(f"{s} {n}/{t}" for s, (n, t) in sorted(par_source.items(), key=lambda x: -x[1][0]) if n))
    print(f"Historique : {len(history)} articles sur {data['historique_jours']} jours")
    for z, v in data["zones"].items():
        print(f"  {z} :", " / ".join(" · ".join(c["label"]) + f" ({c['sources']})" for c in v["jour"][:12]))
    print("Tendances par zone :", ", ".join(f"{z} {len(v['jour'])}/{len(v['semaine'])}" for z, v in data["zones"].items()))
    for name in ("tendances", "semaine"):
        print(f"{name} : {len(data[name])} sujets")
        for c in data[name][:8]:
            print(f"  [{c['sources']} médias, {c['n']} art.] {' · '.join(c['label'])} — {c['articles'][0]['t'][:70]}")
            print("     nuage :", ", ".join(m[0] + "↑" * m[2] + f"({m[1]})" for m in c["mots"]))
    for e in data["errors"]:
        print(f"  ERREUR {e['source']} / {e['section']} : {e['message']}")


if __name__ == "__main__":
    main()
