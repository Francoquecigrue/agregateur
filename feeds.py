"""Liste des flux suivis. Ajoute, retire ou commente des lignes librement.

Chaque flux : (média, rubrique, URL).
"""

FEEDS = [
    # fact-checking : avant RTBF et Le Monde, pour que leurs articles portent ce nom
    ("Les Décodeurs", "Vérification", "https://www.lemonde.fr/les-decodeurs/rss_full.xml"),
    ("RTBF Faky", "Vérification", "https://rss.rtbf.be/article/rss/highlight_rtbf_fact-checking.xml"),
    # vidéos et podcasts : visibles seulement dans leur fil
    ("Blast (vidéos)", "Vidéo", "https://www.youtube.com/feeds/videos.xml?channel_id=UC__xRB5L4toU9yYawt_lIKg"),
    ("Mediapart (vidéos)", "Vidéo", "https://www.youtube.com/feeds/videos.xml?channel_id=UCdnaDhU-LDQrIEEmSIfq0-Q"),
    ("Affaires sensibles", "Podcast", "https://radiofrance-podcast.net/podcast09/podcast_0b91efaf-26e6-11e4-907f-782bcb6744eb.xml"),
    ("Les Pieds sur terre", "Podcast", "https://radiofrance-podcast.net/podcast09/podcast_14303c46-3c2f-486f-a063-fadf9719bff3.xml"),
    ("LSD, la série documentaire", "Podcast", "https://radiofrance-podcast.net/podcast09/podcast_fb8db8c6-20b0-4189-977e-07f112c3de79.xml"),
    ("Le Code a changé", "Podcast", "https://radiofrance-podcast.net/podcast09/podcast_3957c833-0b28-4314-8427-2a1d1e103381.xml"),
    ("Une invention sans avenir", "Cinéma", "https://feeds.acast.com/public/shows/60adfcede5902e0012012734"),
    ("Parasite", "Cinéma", "https://anchor.fm/s/f38a04dc/podcast/rss"),
    # La Libre Belgique — liste officielle : https://www.lalibre.be/rss/about/
    ("La Libre", "Belgique", "https://www.lalibre.be/arc/outboundfeeds/rss/section/belgique/?outputType=xml"),
    ("La Libre", "International", "https://www.lalibre.be/arc/outboundfeeds/rss/section/international/?outputType=xml"),
    ("La Libre", "Économie", "https://www.lalibre.be/arc/outboundfeeds/rss/section/economie/?outputType=xml"),
    ("La Libre", "Planète", "https://www.lalibre.be/arc/outboundfeeds/rss/section/planete/?outputType=xml"),
    ("La Libre", "Culture", "https://www.lalibre.be/arc/outboundfeeds/rss/section/culture/?outputType=xml"),
    ("La Libre", "Débats", "https://www.lalibre.be/arc/outboundfeeds/rss/section/debats/?outputType=xml"),

    # Le Soir — à vérifier avec : python check_feeds.py "Le Soir"
    ("Le Soir", "Général", "https://www.lesoir.be/rss2/2/cible_principale"),
    ("Le Soir", "Belgique", "https://www.lesoir.be/rss2/11/cible_principale"),
    ("Le Soir", "Europe", "https://www.lesoir.be/rss2/31876/cible_principale"),

    # RTBF
    ("RTBF", "Info", "https://rss.rtbf.be/article/rss/highlight_rtbf_info.xml?source=internal"),
    ("RTBF", "Dernière minute", "https://rss.rtbf.be/article/rss/rtbfinfo_homepage.xml"),
    ("RTBF", "Belgique", "https://rss.rtbf.be/article/rss/highlight_rtbfinfo_info-belgique.xml?source=internal"),
    ("RTBF", "Monde", "https://rss.rtbf.be/article/rss/highlight_rtbfinfo_monde-europe.xml?source=internal"),
    ("RTBF", "Économie", "https://rss.rtbf.be/article/rss/highlight_rtbfinfo_info-economie.xml?source=internal"),
    ("RTBF", "Sport", "https://rss.rtbf.be/article/rss/highlight_rtbf_sport.xml?source=internal"),

    # Le Monde
    ("Le Monde", "À la une", "https://www.lemonde.fr/rss/une.xml"),
    ("Le Monde", "International", "https://www.lemonde.fr/international/rss_full.xml"),
    ("Le Monde", "Politique", "https://www.lemonde.fr/politique/rss_full.xml"),
    ("Le Monde", "Économie", "https://www.lemonde.fr/economie/rss_full.xml"),
    ("Le Monde", "Culture", "https://www.lemonde.fr/culture/rss_full.xml"),
    ("Le Monde", "Planète", "https://www.lemonde.fr/planete/rss_full.xml"),

    # Libération
    ("Libération", "À la une", "https://www.liberation.fr/arc/outboundfeeds/rss-all/collection/accueil-une/?outputType=xml"),
    ("Libération", "Politique", "https://www.liberation.fr/arc/outboundfeeds/rss-all/category/politique/?outputType=xml"),
    ("Libération", "International", "https://www.liberation.fr/arc/outboundfeeds/rss-all/category/international/?outputType=xml"),
    ("Libération", "Économie", "https://www.liberation.fr/arc/outboundfeeds/rss-all/category/economie/?outputType=xml"),
    ("Libération", "Culture", "https://www.liberation.fr/arc/outboundfeeds/rss-all/category/culture/?outputType=xml"),

    # Le Figaro
    ("Le Figaro", "À la une", "https://www.lefigaro.fr/rss/figaro_actualites.xml"),
    ("Le Figaro", "Politique", "https://www.lefigaro.fr/rss/figaro_politique.xml"),
    ("Le Figaro", "International", "https://www.lefigaro.fr/rss/figaro_international.xml"),
    ("Le Figaro", "Économie", "https://www.lefigaro.fr/rss/figaro_economie.xml"),
    ("Le Figaro", "Culture", "https://www.lefigaro.fr/rss/figaro_culture.xml"),
    ("Franceinfo", "À la une", "https://www.francetvinfo.fr/titres.rss"),
    ("Franceinfo", "France", "https://www.francetvinfo.fr/france.rss"),
    ("Franceinfo", "Monde", "https://www.francetvinfo.fr/monde.rss"),
    ("Franceinfo", "Politique", "https://www.francetvinfo.fr/politique.rss"),
    ("L'Humanité", "Général", "https://www.humanite.fr/feed"),
    # Observatoire des médias Bolloré : visibles seulement dans leur groupe
    ("CNews", "Général", "https://www.cnews.fr/rss.xml"),
    ("Europe 1", "Général", "https://www.europe1.fr/rss.xml"),
    ("JDD", "Général", "https://www.lejdd.fr/rss.xml"),
    ("Capital", "Économie", "https://feed.prismamediadigital.com/v1/cap/rss"),
    ("Front populaire", "Général", "https://frontpopulaire.fr/rss"),

    # Mediapart (entièrement réservé aux abonnés)
    ("Mediapart", "À la une", "https://www.mediapart.fr/articles/feed"),

    # Presse flamande (en néerlandais : bouton « Traduire »)
    ("VRT NWS", "Nieuws", "https://www.vrt.be/vrtnws/nl.rss.articles.xml"),
    ("De Standaard", "Nieuws", "https://www.standaard.be/rss"),
    ("De Morgen", "Nieuws", "https://www.demorgen.be/rss.xml"),
    ("HLN", "Nieuws", "https://www.hln.be/home/rss.xml"),
    ("Knack", "Nieuws", "https://www.knack.be/feed/"),

    # International (en anglais : titres et résumés traduits automatiquement)
    ("BBC", "Monde", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("Al Jazeera", "Monde", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("The Guardian", "Monde", "https://www.theguardian.com/world/rss"),
    ("DW", "Monde", "https://rss.dw.com/xml/rss-en-world"),
    ("New York Times", "Monde", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"),
    ("Politico Europe", "Europe", "https://www.politico.eu/feed/"),
    ("ANSA", "Monde", "https://www.ansa.it/english/news/english_nr_rss.xml"),

    # International en français
    ("France 24", "Monde", "https://www.france24.com/fr/rss"),
    ("RFI", "Monde", "https://www.rfi.fr/fr/rss"),
    ("Euronews", "Monde", "https://fr.euronews.com/rss"),
    ("BBC Afrique", "Monde", "https://www.bbc.com/afrique/index.xml"),
    ("Courrier international", "Monde", "https://www.courrierinternational.com/feed/all/rss.xml"),
    ("Le Monde diplomatique", "Monde", "https://www.monde-diplomatique.fr/rss/"),
    ("The Conversation", "Planète & sciences", "https://theconversation.com/fr/articles.atom"),

    # Indépendants belges
    ("Alter Échos", "Société", "https://www.alterechos.be/feed/"),
    ("Daardaar", "Belgique", "https://daardaar.be/feed/"),
    ("Wilfried", "Belgique", "https://wilfriedmag.be/feed/"),
    ("Médor", "Enquête", "https://medor.coop/rss.xml"),
    ("Tchak", "Général", "https://www.tchak.be/feed/"),
    ("DeWereldMorgen", "Nieuws", "https://www.dewereldmorgen.be/rss.xml"),

    # Indépendants français
    ("Reporterre", "Planète", "https://reporterre.net/spip.php?page=backend-simple"),
    ("Basta!", "Société", "https://basta.media/spip.php?page=backend"),
    ("Disclose", "Enquête", "https://disclose.ngo/feed/"),
    ("StreetPress", "Société", "https://www.streetpress.com/rss.xml"),
    ("Politis", "À la une", "https://www.politis.fr/flux-rss/"),
    ("Alternatives Économiques", "Économie", "https://www.alternatives-economiques.fr/rss.xml"),
    ("Arrêt sur images", "Médias", "https://api.arretsurimages.net/api/public/rss/all-content"),
    ("Les Jours", "À la une", "https://lesjours.fr/rss.xml"),
    ("Blast", "À la une", "https://api.blast-info.fr/rss.xml"),
    ("Frustration", "Général", "https://www.frustrationmagazine.fr/feed/"),
    ("Regards", "Général", "https://regards.fr/feed/"),
    ("Mediacités", "France", "https://www.mediacites.fr/feed/"),
    ("Marsactu", "France", "https://marsactu.fr/feed/"),
    ("Splann!", "Général", "https://splann.org/feed/"),
    ("Vert", "Planète", "https://vert.eco/feed"),
    ("Bon Pote", "Planète", "https://bonpote.com/feed/"),
    ("Le Grand Continent", "Général", "https://legrandcontinent.eu/fr/feed/"),
    ("Socialter", "Général", "https://www.socialter.fr/rss"),
    ("CQFD", "Général", "https://cqfd-journal.org/spip.php?page=backend"),
    ("Lundi matin", "Général", "https://lundi.am/spip.php?page=backend"),
    ("The Intercept", "Général", "https://theintercept.com/feed/?rss"),
    ("openDemocracy", "Général", "https://www.opendemocracy.net/rss/"),
]

# Groupes de médias proposés comme filtres (un média peut être dans plusieurs groupes).
# Médias du groupe Bolloré, suivis à part : absents du fil général, des alertes et des tendances.
OBSERVATOIRE = ["CNews", "Europe 1", "JDD", "Capital", "Front populaire"]
VIDEOS = ["Blast (vidéos)", "Mediapart (vidéos)"]
PODCASTS = ["Affaires sensibles", "Les Pieds sur terre", "LSD, la série documentaire", "Le Code a changé",
            "Une invention sans avenir", "Parasite"]
# Les abonnements ajoutés depuis le site (dossier abonnements/, voir abonnements.py) s'ajoutent
# à VIDEOS, PODCASTS ou AJOUTS (sites d'info) au moment de la collecte.
AJOUTS = []
HORS_FIL = OBSERVATOIRE + VIDEOS + PODCASTS  # absents du fil « Tout », des alertes et des tendances
FORMATS = {**{s: "vidéo" for s in VIDEOS}, **{s: "podcast" for s in PODCASTS}}

GROUPS = [
    ("Presse belge", ["La Libre", "Le Soir", "RTBF"]),
    ("Presse française", ["Le Monde", "Libération", "Le Figaro", "Franceinfo", "L'Humanité"]),
    ("International", ["BBC", "Al Jazeera", "The Guardian", "DW", "New York Times", "Politico Europe", "ANSA",
                       "The Intercept", "openDemocracy", "Investigate Europe"]),
    ("International en français", ["France 24", "RFI", "Euronews", "BBC Afrique", "Courrier international",
                                   "Le Monde diplomatique", "The Conversation"]),
    ("Presse flamande", ["VRT NWS", "De Standaard", "De Morgen", "HLN", "Knack"]),
    ("Indépendants belges", ["Alter Échos", "Daardaar", "Wilfried", "Médor", "Apache", "Tchak", "DeWereldMorgen", "MO*"]),
    ("Indépendants français", ["Mediapart", "Reporterre", "Basta!", "Disclose", "StreetPress", "Politis",
                               "Alternatives Économiques", "Arrêt sur images", "Les Jours", "Blast",
                               "Mediacités", "Marsactu", "Splann!", "Vert", "Bon Pote", "Le Grand Continent",
                               "Socialter", "CQFD", "Lundi matin", "Frustration", "Regards"]),
    ("Vérification des faits", ["Les Décodeurs", "RTBF Faky"]),
    ("Mes ajouts", AJOUTS),
    ("Vidéos", VIDEOS),
    ("Podcasts", PODCASTS),
    ("Observatoire Bolloré", OBSERVATOIRE),
]

# Médias dont tous les articles sont payants, même si le flux ne le dit pas.
ALWAYS_PAYING = {"Mediapart", "Arrêt sur images", "Les Jours", "Wilfried"}

# Langue des médias qui ne publient pas en français (bouton « Traduire »).
LANGUAGES = {s: "nl" for s in ("VRT NWS", "De Standaard", "De Morgen", "HLN", "Knack", "Apache", "DeWereldMorgen", "MO*")}
# Les médias en anglais restent en version originale (choix d'Arnaud).
