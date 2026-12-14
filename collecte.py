"""Collecte des flux RSS et stockage dans SQLite.

Utilisable seul :  python collecte.py
"""

import html
import re
import sqlite3
import time
from calendar import timegm
from pathlib import Path

import feedparser

from feeds import FEEDS

DB_PATH = Path(__file__).with_name("articles.db")
USER_AGENT = "AgregateurPerso/0.1 (+lecteur RSS personnel)"
MIN_INTERVAL = 15 * 60  # ne pas réinterroger un flux plus d'une fois toutes les 15 min
TIMEOUT = 20

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    link       TEXT PRIMARY KEY,
    title      TEXT NOT NULL,
    summary    TEXT,
    source     TEXT NOT NULL,
    section    TEXT,
    access     TEXT NOT NULL DEFAULT 'free',   -- free | member | paying
    published  INTEGER,                         -- timestamp UTC
    fetched_at INTEGER NOT NULL,
    read       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_published ON articles(published DESC);
CREATE TABLE IF NOT EXISTS feed_status (
    url        TEXT PRIMARY KEY,
    last_fetch INTEGER,
    ok         INTEGER,
    message    TEXT
);
"""


def connect(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def clean_summary(raw, limit=1000):
    """Retire le HTML et coupe le résumé à une longueur raisonnable."""
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


PAYWALL_HINTS = ("premium", "abonné", "abonne", "soir+", "payant", "paying")


def access_level(entry):
    """Déduit si l'article est gratuit, réservé aux inscrits ou payant.

    - La Libre : balise dcterms:accessRights (FREE / MEMBER / PAYING).
    - Autres médias : recherche d'indices dans les catégories (à affiner
      quand on saura comment Le Soir marque ses articles payants).
    """
    rights = (entry.get("dcterms_accessrights") or "").strip().upper()
    if rights == "PAYING":
        return "paying"
    if rights == "MEMBER":
        return "member"
    if rights == "FREE":
        return "free"
    for tag in entry.get("tags", []) or []:
        term = (tag.get("term") or "").lower()
        if any(h in term for h in PAYWALL_HINTS):
            return "paying"
    return "free"


IMG_RE = re.compile(r"""<img[^>]+src=["']([^"']+)["']""", re.I)


def image_url(entry):
    """Renvoie l'URL de l'image fournie par le flux (on ne copie pas le fichier)."""
    candidates = []
    for m in entry.get("media_content", []) or []:
        # seulement de vraies images (YouTube met ici l'adresse du lecteur, en application/x-shockwave-flash)
        if m.get("medium") in (None, "image") and (m.get("type") or "image").startswith("image"):
            candidates.append(m.get("url"))
    for m in entry.get("media_thumbnail", []) or []:
        candidates.append(m.get("url"))
    for l in entry.get("links", []) or []:
        if l.get("rel") == "enclosure" and (l.get("type") or "").startswith("image"):
            candidates.append(l.get("href"))
    if (entry.get("image") or {}).get("href"):  # image d'épisode de podcast (itunes:image)
        candidates.append(entry["image"]["href"])
    found = IMG_RE.search(entry.get("summary") or "")
    if found:
        candidates.append(html.unescape(found.group(1)))
    vid = entry.get("yt_videoid")  # flux YouTube : miniature standard de la vidéo
    if vid:
        candidates.append(f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg")
    for url in candidates:
        if url and url.startswith(("https://", "http://")):
            return url.replace("http://", "https://", 1)
    return None


def published_ts(entry):
    parsed = entry.get("published_parsed") or entry.get("updated_parsed") or entry.get("created_parsed")
    return timegm(parsed) if parsed else None


def store_entries(conn, source, section, entries, now):
    count = 0
    for e in entries:
        link = (e.get("link") or "").strip()
        title = (e.get("title") or "").strip()
        if not link or not title:
            continue
        cur = conn.execute(
            """INSERT INTO articles (link, title, summary, source, section, access, published, fetched_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(link) DO UPDATE SET
                   title = excluded.title,
                   summary = excluded.summary,
                   access = CASE WHEN excluded.access != 'free'
                                 THEN excluded.access ELSE articles.access END""",
            (link, html.unescape(title), clean_summary(e.get("summary")), source, section,
             access_level(e), published_ts(e) or now, now),
        )
        count += cur.rowcount
    return count


def fetch_feed(conn, source, section, url, force=False):
    now = int(time.time())
    row = conn.execute("SELECT last_fetch FROM feed_status WHERE url = ?", (url,)).fetchone()
    if not force and row and row["last_fetch"] and now - row["last_fetch"] < MIN_INTERVAL:
        return None  # trop tôt

    try:
        d = feedparser.parse(url, agent=USER_AGENT, request_headers={"Accept-Language": "fr"})
        status = getattr(d, "status", None)
        if status and status >= 400:
            raise RuntimeError(f"HTTP {status}")
        if d.bozo and not d.entries:
            raise RuntimeError(f"flux illisible : {d.bozo_exception}")
        n = store_entries(conn, source, section, d.entries, now)
        ok, msg = 1, f"{len(d.entries)} articles"
    except Exception as exc:  # un flux en panne ne doit pas bloquer les autres
        n, ok, msg = 0, 0, str(exc)[:200]

    conn.execute(
        "INSERT OR REPLACE INTO feed_status (url, last_fetch, ok, message) VALUES (?, ?, ?, ?)",
        (url, now, ok, msg),
    )
    conn.commit()
    return n


def fetch_all(force=False, conn=None):
    own = conn is None
    conn = conn or connect()
    try:
        for source, section, url in FEEDS:
            fetch_feed(conn, source, section, url, force=force)
        # garder la base légère : on oublie les articles de plus de 30 jours
        conn.execute("DELETE FROM articles WHERE published < ?", (int(time.time()) - 30 * 86400,))
        conn.commit()
    finally:
        if own:
            conn.close()


if __name__ == "__main__":
    import socket
    socket.setdefaulttimeout(TIMEOUT)
    conn = connect()
    fetch_all(force=True, conn=conn)
    for r in conn.execute("SELECT url, ok, message FROM feed_status ORDER BY url"):
        print(("OK    " if r["ok"] else "ERREUR"), r["message"], "\n      ", r["url"])
    total = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
    print(f"\n{total} articles en base ({DB_PATH.name})")
