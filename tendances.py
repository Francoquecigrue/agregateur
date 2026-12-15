"""Regroupe les articles de médias différents qui parlent du même sujet.

Pas d'IA : on compare les mots significatifs des titres (et du début des résumés).
Deux articles de médias différents sont reliés s'ils partagent au moins deux mots
rares. Un sujet devient une « tendance » s'il est couvert par au moins MIN_SOURCES médias.
"""

import math
import re
import unicodedata
from collections import Counter, defaultdict

MIN_SOURCES = 3
MIN_SHARED = 2       # mots rares en commun pour relier deux articles
MAX_CLUSTER = 120
MAX_ARTICLES = 16    # articles gardés par tendance (12 affichés, le reste sert au filtre par mot)
MAX_TERMES = 25      # taille du nuage de mots clés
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


# mots trop vagues pour un nuage, en plus des mots vides
STOP_NUAGE = set("""
plusieurs lors notamment selon aupres cependant pendant ainsi encore depuis toujours apres avant
sujet sujets question questions article articles lire aussi selon contre entre autre autres
personne personnes partie parti cours point points place temps heure heures fois chose choses
francais francaise belge belges monde pays france belgique etat etats gens part
mardi mercredi soir matin nuit week-end weekend midi
decouvrez decouvrir pourrons pourra peuvent doivent devrait reste pres dernier derniere demande
annonce annonces explique estime affirme assure indique souligne raconte veulent voulait
after with from that this have been will about into over their they what when access says said
vert tour sortent sortie sorti troisieme deuxieme quatrieme seconde dernier derniers derniere dernieres
publie revele revelations reagit reagi lance lancent ouvre ferme prend prise donne passe vient venir
mettre mise met pourraient devront devraient aurait auraient serait seraient etaient semble sembl
grande grands enfin plutot moment debut suite fois tard bientot loin haut bas long longue courte
possible possibles nombreux nombreuses certains certaines chaque autant beaucoup tant trop vraiment
hui ceux celles quelque quelques quelqu nouvel ancien ancienne anciens
""".split())


# seuls mots permis à l'intérieur d'une expression (« réforme des retraites », « chute du gouvernement »)
LIENS = set("de des du la le les l d a au aux en et sur pour".split())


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


def spans(text):
    """Mots significatifs avec leur position et leur place dans le texte, pour former des expressions."""
    out = []
    for pos, m in enumerate(WORD.finditer(text or "")):
        raw = re.split(r"['’]", m.group())[-1].strip("-")
        norm = plain(raw)
        if len(norm) < 4 or norm in STOP or norm in STOP_NUAGE or norm.isdigit():
            continue
        if len(norm) > 5 and norm.endswith(("s", "x")):
            norm = norm[:-1]
        start = m.start() + m.group().rfind(raw)
        out.append((pos, norm, start, start + len(raw), raw))
    return out


def termes(text):
    """Termes d'un texte : mots seuls et expressions de deux mots (« réforme des retraites »)."""
    ws = spans(text)
    out = {}
    for w in ws:
        out.setdefault(w[1], (w[4], w[0] == 0))
    for a, b in zip(ws, ws[1:]):
        # deux mots significatifs voisins, au plus un mot vide entre eux (« des », « de la »)
        between = text[a[3]:b[2]]
        liens = [plain(w) for w in re.findall(r"[^\W\d_]+", between)]
        if (b[0] - a[0] <= 3 and not re.search(r"[.,;:!?«»\"()|–—]", between)
                and all(w in LIENS for w in liens)):
            out.setdefault(a[1] + " " + b[1], (text[a[2]:b[3]], a[0] == 0))
    return out


def hausse_globale(articles, now):
    """Termes plus cités dans les titres des dernières 24 h que dans ceux des 24 h d'avant."""
    cur, prev = Counter(), Counter()
    for a in articles:
        age = now - a["d"]
        if 0 <= age < 2 * 86400:
            (cur if age < 86400 else prev).update(termes(a["t"]).keys())
    return {t for t, c in cur.items() if c >= 4 and c >= 2 * prev[t] + 2}


def nuage(items, resumes, df_global, n_global, montent):
    """Nuage d'une tendance : jusqu'à MAX_TERMES termes pondérés par leur spécificité.

    Renvoie (termes, index par article) ; chaque terme = [texte, poids 1-5, en hausse 0/1].
    """
    par_article, forms, sources = [], defaultdict(Counter), defaultdict(set)
    for a in items:
        ts = termes(a["t"])
        for k, v in termes((resumes or {}).get(a["l"], "")).items():
            ts.setdefault(k, v)
        par_article.append(set(ts))
        for k, (v, debut) in ts.items():
            # la majuscule d'un début de titre ne dit rien : ces formes comptent moins
            forms[k][v] += 1 if debut else 3
            sources[k].add(a["s"])
    cdf = Counter(k for ts in par_article for k in ts)
    def score(k):
        idf = math.log((n_global + 1) / (df_global.get(k, 0) + 1)) + 1
        return cdf[k] * len(sources[k]) ** 0.5 * idf
    # une expression doit revenir dans au moins deux articles de deux médias
    candidats = {k for k, c in cdf.items() if c >= 2 and len(sources[k]) >= 2}
    expr = {k for k in candidats if " " in k}
    # un mot seul n'apporte rien s'il apparaît presque toujours dans une expression déjà retenue
    for k in list(candidats - expr):
        dans = max((cdf[e] for e in expr if k in e.split()), default=0)
        if dans and cdf[k] - dans < 2:
            candidats.discard(k)
    # « Zelensky à Bruxelles » n'apporte rien si « Zelensky » et « Bruxelles » sont déjà là
    seuls = candidats - expr
    candidats = {k for k in candidats if " " not in k or not set(k.split()) <= seuls}
    # deux expressions qui se chevauchent (« réforme retraite », « retraite gouvernement ») : garder la plus forte
    choisis = []
    for k in sorted(candidats, key=score, reverse=True):
        if " " in k and any(" " in c and set(k.split()) & set(c.split()) and cdf[c] >= cdf[k] for c in choisis):
            continue
        choisis.append(k)
        if len(choisis) >= MAX_TERMES:
            break
    if not choisis:
        return [], [[] for _ in items]
    top = score(choisis[0])
    out = []
    for k in choisis:
        # formes regroupées sans tenir compte de la casse, puis la plus fréquente du groupe
        groupes = defaultdict(Counter)
        for f, c in forms[k].items():
            groupes[f.lower()][f] += c
        meilleur = max(groupes.values(), key=lambda g: sum(g.values()))
        txt = meilleur.most_common(1)[0][0]
        r = score(k) / top
        poids = 5 if r >= 0.8 else 4 if r >= 0.6 else 3 if r >= 0.4 else 2 if r >= 0.25 else 1
        out.append([txt, poids, int(k in montent)])
    index = [[i for i, k in enumerate(choisis) if k in ts] for ts in par_article]
    return out, index


def clusters(articles, since, now=None, half_life=HALF_LIFE, resumes=None):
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

    # pour les nuages : fréquence de chaque terme sur toute la période, et termes en hausse depuis la veille
    df_global = Counter(k for a in recent for k in set(termes(a["t"])) | set(termes((resumes or {}).get(a["l"], ""))))
    montent = hausse_globale(articles, now)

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
        mots, par_article = nuage(items, resumes, df_global, n, montent)
        gardes = []
        for a, ks in list(zip(items, par_article))[:MAX_ARTICLES]:
            g = {k: a.get(k) for k in ("l", "t", "s", "d", "i", "a")}
            if ks:
                g["k"] = ks
            gardes.append(g)
        result.append({
            "label": label,
            "sources": len(sources),
            "recent": latest_hours,
            "score": len(sources) * 0.5 ** ((now - newest) / half_life),
            "n": count,
            "d": items[0]["d"],
            "mots": mots,
            "articles": gardes,
        })
    result.sort(key=lambda c: (c["score"], c["n"]), reverse=True)
    for c in result:
        c["score"] = round(c["score"], 2)
    return result
