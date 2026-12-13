"""Vérifie les flux de feeds.py depuis ta machine.

    python check_feeds.py              # tous les flux
    python check_feeds.py "Le Soir"    # un seul média

Pour chaque flux : état, nombre d'articles, date du plus récent, répartition
gratuit / compte requis / payant, et les balises ou catégories inhabituelles
trouvées (utile pour repérer comment un média signale ses articles payants).
"""

import socket
import sys
from collections import Counter
from datetime import datetime, timezone
from calendar import timegm

import feedparser

from collecte import TIMEOUT, USER_AGENT, access_level, clean_summary, image_url, published_ts
from feeds import FEEDS

STANDARD_KEYS = {
    "title", "title_detail", "link", "links", "summary", "summary_detail", "id", "guidislink",
    "published", "published_parsed", "updated", "updated_parsed", "authors", "author",
    "author_detail", "tags", "media_content", "media_thumbnail", "media_credit", "credit",
    "content", "comments", "href", "media_description", "dcterms_accessrights",
}


def check(source, section, url):
    print(f"\n{source} — {section}\n  {url}")
    try:
        d = feedparser.parse(url, agent=USER_AGENT)
    except Exception as exc:
        print(f"  ERREUR : {str(exc)[:150]}")
        return False
    status = getattr(d, "status", None)
    if (status and status >= 400) or not d.entries:
        reason = f"HTTP {status}" if status else (d.get("bozo_exception") or "aucun article")
        print(f"  ERREUR : {reason}")
        return False

    dates = [published_ts(e) for e in d.entries if published_ts(e)]
    newest = datetime.fromtimestamp(max(dates), timezone.utc).astimezone() if dates else None
    access = Counter(access_level(e) for e in d.entries)
    extra = Counter(k for e in d.entries for k in e.keys() if k not in STANDARD_KEYS)
    tags = Counter(t.get("term") for e in d.entries for t in (e.get("tags") or []))

    if not dates:
        print("  ATTENTION : aucune date de publication dans ce flux")
    print(f"  OK : {len(d.entries)} articles"
          + (f", le plus récent le {newest:%d/%m à %H:%M}" if newest else ""))
    print(f"  Accès : {access.get('free', 0)} gratuits, {access.get('member', 0)} compte requis, "
          f"{access.get('paying', 0)} payants")
    full = [e for e in d.entries if e.get("content")]
    lens = sorted(len(clean_summary(e.get("summary"), limit=10**6)) for e in d.entries)
    full_lens = sorted(len(clean_summary(e.content[0].get("value"), limit=10**6)) for e in full)
    print(f"  Résumé : {lens[len(lens) // 2]} caractères en médiane (max {lens[-1]})")
    print(f"  Texte complet (content:encoded) : {len(full)}/{len(d.entries)} articles"
          + (f", {full_lens[len(full_lens) // 2]} caractères en médiane" if full else ""))
    imgs = [image_url(e) for e in d.entries]
    print(f"  Images : {sum(1 for i in imgs if i)}/{len(d.entries)} articles"
          + (f", ex. {next(i for i in imgs if i)}" if any(imgs) else ""))
    if not any(imgs):
        e = d.entries[0]
        print("  Pas d'image trouvée. Champs du premier article :", ", ".join(sorted(e.keys())))
        for k in ("media_content", "media_thumbnail", "links", "content"):
            if e.get(k):
                print(f"    {k} : {str(e.get(k))[:300]}")
    if extra:
        print("  Balises non standard :", ", ".join(f"{k} ({n})" for k, n in extra.most_common()))
    if tags:
        print("  Catégories :", ", ".join(f"{t} ({n})" for t, n in tags.most_common(15)))
    return True


def main():
    socket.setdefaulttimeout(TIMEOUT)
    args = sys.argv[1:]
    source = FEEDS
    if "--candidats" in args:
        from candidats import CANDIDATES
        source = CANDIDATES
        args.remove("--candidats")
    wanted = args[0].lower() if args else None
    feeds = [f for f in source if not wanted or f[0].lower() == wanted]
    if not feeds:
        sys.exit(f"Aucun flux pour « {args[0]} ». Médias connus : "
                 + ", ".join(sorted({f[0] for f in source})))
    results = [check(*f) for f in feeds]
    print(f"\n{sum(results)}/{len(results)} flux fonctionnent.")


if __name__ == "__main__":
    main()
