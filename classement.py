"""Classement des articles par thème quand la rubrique du flux ne suffit pas.

Trois indices, sans IA, du plus fiable au moins fiable :
1. la rubrique lue dans l'adresse de l'article (/binnenland/, /international/…) ;
2. les catégories néerlandaises les plus courantes ;
3. en dernier recours, des mots-clés dans le titre et le résumé (en français,
   après traduction pour la presse flamande, et en néerlandais sur l'original).
"""
import re
import unicodedata
from urllib.parse import urlparse

# Rubriques vues dans les adresses (segments exacts, minuscules, sans accents).
RUBRIQUES = {
    "Belgique": {"binnenland", "belgie", "politique", "belgique", "politiek", "regio", "regionaal", "justitie", "onderwijs",
                 "bruxelles", "brussel", "antwerpen", "gent", "vlaanderen", "wallonie", "regions", "societe-belge"},
    "France": {"france", "politique-france"},
    "Monde": {"buitenland", "wereld", "europa", "international", "monde", "oorlog-in-oekraine", "oekraine",
              "midden-oosten", "verenigde-staten", "europe", "afrique", "ameriques", "asie-pacifique",
              "proche-orient", "ukraine"},
    "Économie": {"economie", "economie-en-beurs", "mijn-geld", "geld", "beurs", "tech-ai", "technologie",
                 "technologie-ai-sociale-media-digitaal", "economy", "eco", "argent", "emploi", "entreprises"},
    "Culture": {"cultuur", "media-en-cultuur", "cultuur-media", "tv-cultuur", "tv-series", "film", "muziek",
                "showbizz", "bv", "boeken", "culture", "cinema", "musique", "livres", "series", "televisions-radio"},
    "Sport": {"sport", "voetbal", "belgisch-voetbal", "buitenlands-voetbal", "wielrennen", "veldrijden", "tennis",
              "darts", "formule-1", "bundesliga", "premier-league", "champions-league", "anderlecht", "club-brugge",
              "standard", "aa-gent", "racing-genk", "atletiek", "sports", "football", "rugby", "cyclisme"},
    "Planète & sciences": {"wetenschap", "wetenschap-planeet", "gezondheid", "klimaat", "natuur", "milieu",
                           "planete", "sciences", "sante", "environnement", "climat"},
    "Société": {"beter-leven", "inspiratie", "culinair", "koken-met-de-morgen", "royalty", "nina", "lifestyle",
                "maatschappij", "psychologie", "societe", "puzzels-cartoons", "m-le-mag", "food", "voyages"},
    "Opinions": {"meningen", "opinies", "opinie", "columns", "opinion", "idees", "debats", "editos", "tribunes"},
}
SEGMENT_THEME = {seg: th for th, segs in RUBRIQUES.items() for seg in segs}

# Catégories néerlandaises (correspondance partielle, après THEMES de build_site).
CATEGORIES_NL = [
    ("Belgique", ("justitie", "onderwijs", "binnenland", "belgië", "belgie")),
    ("Monde", ("wereld", "buitenland", "europa", "oekraïne", "oorlog", "nederland", "duitsland", "frankrijk",
               "verenigde staten", "verenigd koninkrijk", "rusland", "israël", "china", "spanje", "italië", "servië",
               "midden-oosten", "afrika", "azië", "amerika", "iran", "gaza", "syrië", "turkije", "polen")),
    ("Économie", ("economie", "beurs", "technologie", "geld", "werk")),
    ("Culture", ("cultuur", "media", "film", "muziek", "boeken", "showbizz", "festival", "kunst", "televisie")),
    ("Sport", ("voetbal", "wielrennen", "veldrijden", "tennis")),
    ("Planète & sciences", ("wetenschap", "natuur", "gezondheid", "klimaat", "milieu")),
    ("Société", ("maatschappij", "psychologie", "culinair", "lifestyle", "royalty")),
    ("Opinions", ("opinie", "column", "mening")),
]

# Mots-clés du dernier recours : mots entiers, comptés dans le titre (x2) et le résumé.
MOTS = {
    "Sport": "football foot match matchs buts champion championnat ligue cyclisme cycliste tennis joueur joueuse "
             "entraineur anderlecht bruges genk mondial olympique diables rouges "
             "voetbal wedstrijd doelpunt trainer speler spelers wielrenner renner koers kampioen competitie "
             "olympische rode duivels veldrit",
    "Monde": "ukraine russie russe poutine israel israelien gaza hamas iran trump etats-unis americain chine chinois "
             "serbie syrie liban otan onu zelensky kremlin washington pekin "
             "oekraine rusland russische poetin israel amerikaanse china navo vn verenigde staten",
    "Belgique": "belge belges belgique flamand flamande flandre wallonie wallon bruxelles anvers gand liege namur "
                "de wever vooruit n-va mr ps cd&v vlaams belang bouchez arizona federal fedéral "
                "belg belgische belgie vlaams vlaamse vlaanderen brussel antwerpen gent luik regering federale "
                "kamer burgemeester",
    "Économie": "economie entreprise entreprises emploi emplois bourse inflation salaire salaires pension pensions "
                "impot impots budget banque faillite licenciement "
                "bedrijf bedrijven werknemers economie beurs inflatie loon lonen pensioen belasting begroting "
                "faillissement ontslagen",
    "Culture": "film films serie acteur actrice musique chanteur chanteuse festival livre roman concert artiste "
               "exposition theatre cinema album "
               "acteur zanger zangeres muziek boek concert tentoonstelling theater bioscoop reeks",
    "Planète & sciences": "climat climatique sante hopital medecin virus scientifiques chercheurs energie "
                          "biodiversite pollution "
                          "klimaat gezondheid ziekenhuis dokter wetenschappers onderzoekers vervuiling",
}


def _plain(text):
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


MOTS = {th: set(_plain(m).split()) for th, m in MOTS.items()}
EXPRESSIONS = {th: {m for m in ms if " " in m} for th, ms in MOTS.items()}


def par_adresse(link):
    """Thème déduit des premiers segments de l'adresse de l'article, ou None."""
    for seg in [s for s in urlparse(link or "").path.lower().split("/") if s][:3]:
        th = SEGMENT_THEME.get(_plain(seg))
        if th:
            return th
    return None


def par_categorie_nl(terms):
    for term in terms:
        low = _plain(term)
        for th, keys in CATEGORIES_NL:
            if any(_plain(k) in low for k in keys):
                return th
    return None


def par_mots(*textes, titre=""):
    """Dernier recours : thème le plus cité, avec au moins deux indices (le titre compte double)."""
    score = {}
    for texte, poids in [(titre, 2)] + [(t, 1) for t in textes]:
        mots = set(re.findall(r"[a-z0-9&'-]+", _plain(texte)))
        for th, liste in MOTS.items():
            n = len(mots & liste)
            if n:
                score[th] = score.get(th, 0) + n * poids
    if not score:
        return None
    th, best = max(score.items(), key=lambda kv: kv[1])
    second = sorted(score.values())[-2] if len(score) > 1 else 0
    return th if best >= 2 and best > second else None
