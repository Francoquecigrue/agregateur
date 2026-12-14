"""Regroupe les articles de médias différents qui parlent du même sujet.

Pas d'IA : on compare les mots significatifs des titres (et du début des résumés).
Deux articles de médias différents sont reliés s'ils partagent au moins deux mots
rares. Un sujet devient une « tendance » s'il est couvert par au moins MIN_SOURCES médias.
"""

import re
import unicodedata
from collections import Counter, defaultdict

MIN_SOURCES = 3
MIN_SHARED = 2       # mots rares en commun pour relier deux articles
MAX_CLUSTER = 120
HALF_LIFE = 12 * 3600  # un sujet perd la moitié de son poids toutes les 12 h

STOP = set("""
a ai aie aient aies ait alors apres au aucun aussi autre autres aux avait avant avec avoir ayant
bien c ca car ce ceci cela celle celles celui ces cet cette ceux chez comme comment contre d dans de
depuis des deux doit donc dont du elle elles en encore entre est et etaient etait ete etre eu fait
faire font fut il ils je jour jours l la le les leur leurs lui m ma mais me meme mes moins mon n
ne ni non nos notre nous on ont ou par parce pas peu peut plus pour pourquoi qu quand que quel
quelle quelles quels qui quoi sa sans se selon ses si son sont sous sur ta te tes toi ton tous
tout toute toutes tres trois tu un une vers voici voila vos votre vous y ans annee annees apres
premier premiere nouveau nouvelle nouveaux nouvelles grand grande grands grandes petit petite
selon face fin cas fois ainsi alors toujours deja direct live video photos entretien interview
quoi veut faut dit dire va vont pourrait sera seront etait sont avoir etre fait faits mois
semaine hier aujourd aujourdhui demain lundi mardi mercredi jeudi vendredi samedi dimanche
janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre
suivez minute info infos podcast replay edition breaking update updates news
voor niet naar over door maar ook zijn heeft hebben wordt worden werd deze dit die dat wat
waar hoe wie meer veel geen want toch weer zich haar hun onze jaar jaren eerste nieuwe
""".split())


def plain(text):
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


WORD = re.compile(r"[a-zà-ÿ0-9][a-zà-ÿ0-9'’-]*", re.I)


def words(text):
    """Renvoie [(mot_normalisé, mot_original, nom_propre)] des mots significatifs."""
    out = []
    for pos, raw in enumerate(WORD.findall(text or "")):
        raw = re.split(r"['’]", raw)[-1].strip("-")
        norm = plain(raw)
        if len(norm) < 4 or norm in STOP or norm.isdigit():
            continue
        # ramener pluriels simples au singulier
        if len(norm) > 5 and norm.endswith(("s", "x")):
            norm = norm[:-1]
        out.append((norm, raw, pos > 0 and raw[:1].isupper()))
    return out


def clusters(articles, since, now=None, half_life=HALF_LIFE):
    now = now or max((a["d"] for a in articles), default=0)
    recent = [a for a in articles if a["d"] >= since]
    if not recent:
        return []
    toks, originals = [], defaultdict(Counter)
    capital = Counter()
    for a in recent:
        ws = words(a["t"]) + words((a.get("r") or "")[:160])
        for norm, raw, cap in ws:
            originals[norm][raw] += 1
            capital[norm] += 1 if cap else 0
        toks.append(set(w[0] for w in ws))
    df = Counter(t for ts in toks for t in ts)
    n = len(recent)
    # nom propre : écrit avec une majuscule au milieu d'une phrase dans la plupart des cas
    is_proper = lambda t: capital[t] * 2 >= sum(originals[t].values())
    # mots « rares » : les mots courants sont ignorés, mais un nom propre très cité (Lisnard un jour de
    # candidature) reste utile ; sans cette exception, les plus gros sujets disparaissaient.
    rare = {t for t, c in df.items()
            if 2 <= c <= max(4, n // 25) or (2 <= c <= max(8, n // 4) and is_proper(t))}
    proper = {t for t in rare if is_proper(t)}

    index = defaultdict(list)
    for i, ts in enumerate(toks):
        for t in ts & rare:
            index[t].append(i)

    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    pairs = Counter()
    for t, ids in index.items():
        for i in ids:
            for j in ids:
                if i < j and recent[i]["s"] != recent[j]["s"]:
                    pairs[(i, j)] += 1
    for (i, j), shared in pairs.items():
        # assez de mots rares en commun, dont un nom propre (ou au moins trois mots),
        # et une part suffisante des mots de chaque titre
        common_words = toks[i] & toks[j] & rare
        smaller = max(1, min(len(toks[i] & rare), len(toks[j] & rare)))
        n_proper = len(common_words & proper)
        if (shared >= MIN_SHARED and shared / smaller >= 0.34
                and (n_proper >= 2 or (n_proper == 1 and shared >= 3) or shared >= 4)):
            parent[find(i)] = find(j)

    groups = defaultdict(list)
    for i in range(n):
        groups[find(i)].append(i)

    result = []
    for ids in groups.values():
        sources = {recent[i]["s"] for i in ids}
        if len(sources) < MIN_SOURCES or len(ids) > MAX_CLUSTER:
            continue
        common = Counter(t for i in ids for t in toks[i] & rare)
        ranked = sorted(common.items(), key=lambda tc: (tc[1] >= 2, tc[0] in proper, tc[1]), reverse=True)
        label = [originals[t].most_common(1)[0][0] for t, c in ranked if c >= 2][:3]
        count = len(ids)
        items = sorted((recent[i] for i in ids), key=lambda a: a["d"], reverse=True)
        newest = max(recent[i]["d"] for i in ids)
        latest_hours = sum(1 for i in ids if recent[i]["d"] >= newest - 3 * 3600)
        result.append({
            "label": label,
            "sources": len(sources),
            "recent": latest_hours,
            "score": len(sources) * 0.5 ** ((now - newest) / half_life),
            "n": count,
            "d": items[0]["d"],
            "articles": [{k: a.get(k) for k in ("l", "t", "s", "d", "i", "a")} for a in items[:12]],
        })
    result.sort(key=lambda c: (c["score"], c["n"]), reverse=True)
    for c in result:
        c["score"] = round(c["score"], 2)
    return result
