"""Chaînes YouTube et podcasts ajoutés depuis le téléphone.

Chaque fichier du dossier abonnements/ contient une ligne : un lien (chaîne ou vidéo YouTube,
podcast Apple, Spotify, flux RSS), « youtube: nom de la chaîne » ou le nom d'un podcast. Un « | Nom » en fin de ligne
remplace le nom affiché. Le site propose un bouton qui crée ce fichier sur GitHub.

Les liens sont convertis en flux RSS au moment de la collecte ; le résultat est gardé dans
abonnements.json (publié avec le site) pour ne pas refaire la recherche à chaque collecte.
"""

import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import feedparser

from collecte import TIMEOUT, USER_AGENT

DOSSIER = Path(__file__).with_name("abonnements")
NAVIGATEUR = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
YT_FLUX = "https://www.youtube.com/feeds/videos.xml?channel_id="


def lire_page(url, accept="text/html"):
    req = urllib.request.Request(url, headers={
        "User-Agent": NAVIGATEUR, "Accept": accept, "Accept-Language": "fr",
        "Cookie": "CONSENT=YES+cb; SOCS=CAI",  # évite la page de consentement de YouTube en Europe
    })
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read(3_000_000).decode("utf-8", "replace"), r.geturl()


def entrees():
    """[(fichier, texte, nom imposé)] pour chaque ligne utile du dossier."""
    out = []
    for f in sorted(DOSSIER.glob("*")) if DOSSIER.is_dir() else []:
        if f.name.startswith(".") or f.name.lower() == "lisezmoi.md" or not f.is_file():
            continue
        for ligne in f.read_text(encoding="utf-8", errors="replace").splitlines():
            ligne = ligne.strip()
            if not ligne or ligne.startswith("#"):
                continue
            texte, _, nom = ligne.partition("|")
            out.append((f.name, texte.strip(), nom.strip()))
    return out


def youtube(texte):
    """Flux d'une chaîne ou d'une playlist YouTube, à partir de n'importe quel lien ou @pseudo."""
    if texte.startswith("@"):
        texte = "https://www.youtube.com/" + texte
    if not texte.startswith("http"):
        texte = "https://" + texte
    u = urllib.parse.urlparse(texte)
    q = urllib.parse.parse_qs(u.query)
    if "list" in q and "v" not in q:
        return "https://www.youtube.com/feeds/videos.xml?playlist_id=" + q["list"][0]
    m = re.search(r"/channel/(UC[\w-]{22})", u.path)
    if m:
        return YT_FLUX + m.group(1)
    try:
        page, _ = lire_page(texte)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise RuntimeError("chaîne YouTube introuvable (pseudo ou lien inexact ?)") from None
        raise
    est_video = "v" in q or u.netloc.endswith("youtu.be") or "/shorts/" in u.path or "/live/" in u.path
    motifs = ([r'"channelId":"(UC[\w-]{22})"', r'itemprop="channelId" content="(UC[\w-]{22})"'] if est_video else
              [r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"',
               r'"externalId":"(UC[\w-]{22})"', r'"browseId":"(UC[\w-]{22})"', r'"channelId":"(UC[\w-]{22})"'])
    for motif in motifs:
        m = re.search(motif, page)
        if m:
            return YT_FLUX + m.group(1)
    raise RuntimeError("chaîne YouTube introuvable dans la page")


def youtube_par_nom(nom):
    """Première chaîne trouvée par la recherche YouTube (filtre « chaînes »)."""
    page, _ = lire_page("https://www.youtube.com/results?" + urllib.parse.urlencode({"search_query": nom, "sp": "EgIQAg=="}))
    m = re.search(r'"channelRenderer":\{"channelId":"(UC[\w-]{22})"', page)
    if not m:
        raise RuntimeError("aucune chaîne YouTube trouvée pour ce nom")
    return YT_FLUX + m.group(1)


def itunes(params):
    url = "https://itunes.apple.com/" + params
    page, _ = lire_page(url, accept="application/json")
    res = [r for r in json.loads(page).get("results", []) if r.get("feedUrl")]
    if not res:
        raise RuntimeError("aucun podcast trouvé dans l'annuaire Apple")
    return res[0]["feedUrl"]


def podcast_par_nom(nom):
    return itunes("search?" + urllib.parse.urlencode({"media": "podcast", "country": "FR", "limit": 5, "term": nom}))


def spotify(texte):
    """Spotify ne publie pas de flux : on cherche le même podcast par son nom dans l'annuaire Apple."""
    page, _ = lire_page("https://open.spotify.com/oembed?url=" + urllib.parse.quote(texte.split("?")[0], safe=""),
                        accept="application/json")
    nom = json.loads(page).get("title")
    if not nom:
        raise RuntimeError("nom du podcast introuvable sur Spotify")
    return podcast_par_nom(nom)


def flux_de_page(texte):
    """Lien direct vers un flux, ou page web qui annonce son flux."""
    d = feedparser.parse(texte, agent=USER_AGENT)
    if d.entries:
        return texte
    try:
        page, final = lire_page(texte)
    except Exception:  # site qui refuse les robots : essayer les adresses de flux habituelles
        base = texte.rstrip("/")
        for suffixe in ("/feed/", "/rss.xml", "/rss", "/feed.xml", "/atom.xml", "/spip.php?page=backend", "/index.xml"):
            if feedparser.parse(base + suffixe, agent=USER_AGENT).entries:
                return base + suffixe
        raise
    for m in re.finditer(r"<link[^>]+>", page):
        tag = m.group(0)
        if re.search(r'type="application/(rss|atom)\+xml"', tag):
            h = re.search(r'href="([^"]+)"', tag)
            if h:
                return urllib.parse.urljoin(final, html.unescape(h.group(1)))
    raise RuntimeError("ni flux RSS, ni lien vers un flux dans la page")


def resoudre(texte):
    """Texte saisi → URL du flux."""
    bas = texte.lower()
    if bas.startswith("youtube:"):  # nom d'une chaîne, saisi dans le site
        return youtube_par_nom(texte.split(":", 1)[1].strip())
    if texte.startswith("@") or re.match(r"(https?://)?([\w-]+\.)?(youtube\.com|youtu\.be)/", bas):
        if "feeds/videos.xml" in bas:
            return texte
        return youtube(texte)
    if "podcasts.apple.com" in bas:
        m = re.search(r"/id(\d+)", texte)
        if not m:
            raise RuntimeError("identifiant Apple Podcasts absent du lien")
        return itunes("lookup?id=" + m.group(1))
    if "open.spotify.com" in bas:
        return spotify(texte)
    if not re.match(r"https?://", texte):
        if re.match(r"[\w-]+(\.[\w-]+)+/", texte):
            return flux_de_page("https://" + texte)
        return podcast_par_nom(texte)
    return flux_de_page(texte)


def charger(cache):
    """Ajoute les abonnements à FEEDS / VIDEOS / PODCASTS. Renvoie (nouveau cache, erreurs, liste pour le site)."""
    import feeds
    nouveau, erreurs, liste = {}, [], []
    deja = {f[0] for f in feeds.FEEDS}
    for fichier, texte, nom_impose in entrees():
        info = cache.get(texte)
        if not info:
            try:
                url = resoudre(texte)
                d = feedparser.parse(url, agent=USER_AGENT)
                if not d.entries:
                    raise RuntimeError("le flux trouvé est vide")
                audio = any(l.get("rel") == "enclosure" and (l.get("type") or "audio").startswith("audio")
                            for e in d.entries[:5] for l in e.get("links", []))
                format_ = "vidéo" if "youtube.com/feeds" in url else "podcast" if audio else "article"
                info = {"url": url, "nom": html.unescape(d.feed.get("title") or "").strip() or texte[:40],
                        "format": format_}
                print(f"Abonnement trouvé : {texte} → {info['nom']} ({format_}) {url}")
            except Exception as exc:
                msg = str(exc)[:150]
                print(f"Abonnement introuvable : {texte} : {msg}")
                erreurs.append({"source": texte[:60], "section": "abonnement", "message": msg})
                liste.append({"fichier": fichier, "texte": texte, "erreur": msg})
                continue
        nouveau[texte] = info
        nom = nom_impose or info["nom"]
        if nom in deja:  # deux sources au même nom se mélangeraient
            nom += " (" + {"vidéo": "vidéos", "podcast": "podcast"}.get(info["format"], "ajout") + ")"
        if nom in deja:
            continue
        deja.add(nom)
        rubrique = {"vidéo": "Vidéo", "podcast": "Podcast"}.get(info["format"], "Général")
        feeds.FEEDS.append((nom, rubrique, info["url"]))
        if info["format"] == "vidéo":
            feeds.VIDEOS.append(nom)
        elif info["format"] == "podcast":
            feeds.PODCASTS.append(nom)
        else:
            feeds.AJOUTS.append(nom)
        if info["format"] in ("vidéo", "podcast"):
            feeds.HORS_FIL.append(nom)
            feeds.FORMATS[nom] = info["format"]
        liste.append({"fichier": fichier, "texte": texte, "nom": nom, "format": info["format"]})
    return nouveau, erreurs, liste


if __name__ == "__main__":  # essai : python abonnements.py [--essai lien ou nom…]
    import socket
    import sys
    socket.setdefaulttimeout(TIMEOUT)
    if sys.argv[1:2] == ["--essai"]:
        for t in sys.argv[2:]:
            try:
                u = resoudre(t)
                d = feedparser.parse(u, agent=USER_AGENT)
                print(f"OK {t} → {u} : {d.feed.get('title')!r}, {len(d.entries)} éléments")
            except Exception as exc:
                print(f"ÉCHEC {t} : {exc!r}")
        sys.exit()
    _, err, lst = charger({})
    for x in lst:
        print(x)
