"""Fiche « Qui détient ce média ? » : propriétaire, statut et repères, en quelques lignes.

Rédigé le 14/12/2026 à partir de sources publiques (Wikipédia, presse spécialisée).
Les actionnariats changent : chaque fiche renvoie vers une recherche Wikipédia pour vérifier.
« ligne » décrit le positionnement tel qu'il est couramment présenté, sans jugement.
"""

M = {
    # --- Presse belge ---
    "La Libre": ("IPM Group (famille Le Hodey)", "Quotidien belge fondé en 1884, historiquement catholique, centre droit. IPM édite aussi La DH et L'Avenir."),
    "Le Soir": ("Groupe Rossel (famille Hurbain)", "Quotidien bruxellois fondé en 1887, centre/centre gauche, premier quotidien francophone belge. Rossel détient aussi Sudinfo et des parts de RTL Belgium."),
    "RTBF": ("Service public (Fédération Wallonie-Bruxelles)", "Radio-télévision publique de la Belgique francophone, financée surtout par une dotation publique et la publicité."),
    "BX1": ("Télévision locale publique de Bruxelles (asbl)", "Média régional bruxellois, financé principalement par la Commission communautaire française (COCOF) et la Région."),
    # --- Presse flamande ---
    "VRT NWS": ("Service public flamand (VRT)", "Rédaction info de la radio-télévision publique flamande, financée par la Communauté flamande."),
    "De Standaard": ("Mediahuis (familles Leysen, Baert, Van Thillo et autres)", "Quotidien flamand de référence fondé en 1918, historiquement catholique-flamand, centre droit. Mediahuis possède aussi Het Nieuwsblad, De Tijd et le Gazet van Antwerpen."),
    "De Morgen": ("DPG Media (famille Van Thillo)", "Quotidien flamand né en 1978 dans la mouvance socialiste, aujourd'hui progressiste et urbain. DPG Media possède aussi HLN, VTM et Qmusic."),
    "HLN": ("DPG Media (famille Van Thillo)", "Het Laatste Nieuws, quotidien populaire flamand le plus lu, d'origine libérale (1888)."),
    "Knack": ("Roularta Media Group (famille De Nolf)", "Hebdomadaire d'actualité flamand fondé en 1971. Roularta édite aussi Le Vif/L'Express et Trends."),
    # --- Presse française ---
    "Le Monde": ("Fonds pour l'indépendance de la presse (environ 3/4) et Pôle d'indépendance (rédactions, lecteurs)", "Quotidien du soir fondé en 1944, centre gauche. Xavier Niel a cédé en 2024-2025 ses parts à un fonds de dotation sans but lucratif, en gardant une action. Le groupe détient aussi Télérama, Courrier international, La Vie, Le Nouvel Obs, le HuffPost et 51 % du Monde diplomatique."),
    "Libération": ("Fonds de dotation pour une presse indépendante (créé par Patrick Drahi)", "Quotidien fondé en 1973 autour de Jean-Paul Sartre, gauche. Depuis 2020, il appartient à un fonds de dotation (Altice s'est retiré) ; holding présidée par Denis Olivennes. En 2024, un accord garantit des droits à la rédaction ; un prêt de Daniel Kretinsky a fait débat."),
    "Le Figaro": ("Groupe Dassault (famille Dassault)", "Plus ancien quotidien national (1826), droite libérale-conservatrice. Le groupe Dassault est aussi actif dans l'aéronautique et l'armement."),
    "Franceinfo": ("Service public (France Télévisions et Radio France)", "Offre d'information publique : radio, chaîne TV et site, financés par l'État."),
    "Mediapart": ("Fonds pour une presse libre (structure à but non lucratif)", "Journal en ligne d'investigation fondé en 2008 par Edwy Plenel et d'anciens du Monde, gauche. Financé uniquement par abonnements, sans publicité. Depuis 2019, le capital est « sanctuarisé » et ne peut pas être revendu."),
    "L'Humanité": ("Société éditrice indépendante, soutenue par ses lecteurs", "Quotidien fondé en 1904 par Jean Jaurès, longtemps organe du Parti communiste français, dont il reste proche. Sauvé plusieurs fois par des souscriptions de lecteurs (redressement judiciaire en 2019)."),
    # --- International ---
    "BBC": ("Service public britannique", "Financée surtout par la redevance au Royaume-Uni ; le World Service reçoit aussi des fonds du ministère des Affaires étrangères."),
    "BBC Afrique": ("Service public britannique (BBC World Service)", "Service en français de la BBC pour l'Afrique, financé en partie par le gouvernement britannique."),
    "Al Jazeera": ("État du Qatar", "Chaîne fondée en 1996 à Doha, financée par le gouvernement qatari. Reconnue pour sa couverture du Moyen-Orient, critiquée pour sa proximité avec la politique étrangère du Qatar."),
    "The Guardian": ("Scott Trust (fondation sans actionnaire)", "Quotidien britannique fondé en 1821 à Manchester, centre gauche. Le Scott Trust garantit son indépendance ; le site est gratuit, financé par les dons des lecteurs."),
    "DW": ("Service public allemand (budget fédéral)", "Deutsche Welle, radiodiffuseur international de l'Allemagne, financé par l'État fédéral."),
    "New York Times": ("New York Times Company, contrôlée par la famille Ochs-Sulzberger", "Quotidien américain fondé en 1851, centre gauche, cotée en Bourse mais contrôlée par la famille via des actions à droit de vote spécial."),
    "Politico Europe": ("Axel Springer (Allemagne)", "Édition européenne de Politico, centrée sur les institutions de l'UE. Axel Springer (Bild, Die Welt) possède Politico depuis 2021."),
    "ANSA": ("Coopérative d'éditeurs de journaux italiens", "Première agence de presse italienne, fondée en 1945, détenue par les principaux quotidiens du pays."),
    "France 24": ("Service public (France Médias Monde)", "Chaîne d'information internationale française, financée par l'État."),
    "RFI": ("Service public (France Médias Monde)", "Radio France Internationale, financée par l'État, très écoutée en Afrique."),
    "Euronews": ("Alpac Capital (fonds portugais)", "Chaîne paneuropéenne créée en 1993 par des télévisions publiques. Majoritairement détenue depuis 2022 par Alpac Capital, fonds dont les liens avec l'entourage du gouvernement hongrois ont été pointés par la presse."),
    "Courrier international": ("Groupe Le Monde", "Hebdomadaire fondé en 1990 qui traduit des articles de la presse étrangère."),
    "Le Monde diplomatique": ("Groupe Le Monde (51 %) et Les Amis du Monde diplomatique / salariés (49 %)", "Mensuel fondé en 1954, gauche altermondialiste. La minorité de blocage des lecteurs et salariés protège son indépendance éditoriale."),
    "The Conversation": ("Association à but non lucratif", "Articles écrits par des universitaires avec des journalistes, financés par des universités et organismes de recherche. Gratuit et republiable."),
    "The Intercept": ("Organisation à but non lucratif (États-Unis)", "Média d'investigation fondé en 2014 avec le soutien de Pierre Omidyar (First Look Media), indépendant depuis 2023. Connu pour les révélations Snowden, gauche."),
    "openDemocracy": ("Organisation à but non lucratif (Royaume-Uni)", "Média en ligne fondé en 2001, droits humains et démocratie, financé par des fondations et des lecteurs."),
    "Investigate Europe": ("Coopérative de journalistes", "Équipe d'enquête paneuropéenne fondée en 2016, financée par des fondations et des dons."),
    # --- Indépendants belges ---
    "Alter Échos": ("Agence Alter (asbl)", "Magazine sur les politiques sociales et l'action associative en Belgique francophone."),
    "Daardaar": ("Asbl", "Traduit en français des articles de la presse flamande pour rapprocher les deux communautés."),
    "Wilfried": ("Société éditrice indépendante, fondée par des journalistes", "Magazine trimestriel belge de récits politiques, créé en 2017."),
    "Médor": ("Coopérative (plus de 2 000 coopérateurs)", "Trimestriel belge d'enquête et de récits, sans publicité, fondé en 2015."),
    "Apache": ("Coopérative et actionnaires citoyens", "Site flamand d'investigation fondé en 2010, sans publicité, sur les liens entre politique, immobilier et justice."),
    "Tchak": ("Coopérative", "Magazine belge sur l'agriculture paysanne et l'alimentation, fondé en 2020."),
    "DeWereldMorgen": ("Coopérative / asbl", "Site d'information flamand progressiste fondé en 2010, avec des contributions de citoyens et d'ONG."),
    "MO*": ("Wereldmediahuis (asbl)", "Magazine flamand sur la mondialisation, le Sud et les droits humains, soutenu en partie par la coopération belge au développement."),
    # --- Indépendants français ---
    "Reporterre": ("Association La Pile (sans but lucratif)", "Quotidien en ligne de l'écologie, fondé par Hervé Kempf, financé par les dons des lecteurs, sans publicité."),
    "Basta!": ("Association", "Site d'information sur les luttes sociales, l'environnement et les multinationales, financé par les dons."),
    "Disclose": ("Association à but non lucratif", "ONG de journalisme d'enquête fondée en 2018, financée par les dons et des fondations."),
    "StreetPress": ("Société détenue par ses fondateurs et salariés", "Média en ligne fondé en 2009 : quartiers populaires, extrême droite, police."),
    "Politis": ("Coopérative de lecteurs et salariés", "Hebdomadaire de gauche fondé en 1988, propriété de ses lecteurs et salariés (une personne, une voix)."),
    "Alternatives Économiques": ("Société coopérative (SCOP) de salariés", "Mensuel d'économie fondé en 1980, social et écologiste."),
    "Arrêt sur images": ("Société indépendante, financée par abonnements", "Site de critique des médias fondé par Daniel Schneidermann après l'arrêt de son émission sur France 5 en 2007."),
    "Les Jours": ("Société détenue par ses journalistes fondateurs et des lecteurs", "Site d'enquêtes en séries (« obsessions »), fondé en 2016 par d'anciens de Libération."),
    "Blast": ("Société indépendante financée par les dons", "Média vidéo d'investigation fondé en 2021 par Denis Robert, gauche."),
    "Mediacités": ("Société indépendante (journalistes et lecteurs)", "Média d'investigation locale à Lille, Lyon, Nantes et Toulouse, sans publicité."),
    "Marsactu": ("Société détenue par ses journalistes", "Journal en ligne marseillais d'enquête, repris par sa rédaction en 2015."),
    "Splann!": ("Association", "ONG d'enquête journalistique en Bretagne (agro-industrie, environnement), en français et en breton."),
    "Vert": ("Société indépendante", "Média sur le climat et l'écologie, fondé en 2020, newsletter quotidienne."),
    "Bon Pote": ("Société indépendante, fondée par Thomas Wagner", "Média de vulgarisation sur le climat et la transition écologique."),
    "Le Grand Continent": ("Groupe d'études géopolitiques (association)", "Revue de géopolitique européenne fondée en 2019 à l'École normale supérieure."),
    "Socialter": ("Société indépendante", "Magazine sur l'écologie, l'économie sociale et les alternatives."),
    "CQFD": ("Association", "Mensuel marseillais de critique sociale, fondé en 2003, sans publicité."),
    "Lundi matin": ("Revue autonome (sans actionnaire)", "Revue en ligne hebdomadaire née en 2014, gauche radicale et mouvements sociaux."),
    "Frustration": ("Média indépendant", "Magazine de critique sociale et de lutte des classes, animé par Nicolas Framont, gauche radicale."),
    "Regards": ("Société éditrice indépendante", "Revue et site de la gauche critique, fondés en 1995, historiquement proches du courant communiste refondateur."),
    # --- Vérification, vidéos, podcasts ---
    "Les Décodeurs": ("Groupe Le Monde", "Rubrique de vérification des faits du Monde, créée en 2014."),
    "RTBF Faky": ("Service public (Fédération Wallonie-Bruxelles)", "Articles de fact-checking de la RTBF (rubrique « fact-checking », héritière de la plateforme Faky lancée en 2019)."),
    "Blast (vidéos)": ("Société indépendante financée par les dons", "Chaîne YouTube de Blast, média vidéo d'investigation fondé en 2021 par Denis Robert, gauche."),
    "Mediapart (vidéos)": ("Fonds pour une presse libre (structure à but non lucratif)", "Chaîne YouTube de Mediapart : émissions, entretiens et enquêtes filmées."),
    "Affaires sensibles": ("Service public (Radio France, France Inter)", "Émission et podcast de Fabrice Drouelle qui raconte une affaire judiciaire, politique ou de société."),
    "Les Pieds sur terre": ("Service public (Radio France, France Culture)", "Émission et podcast de reportages sans commentaire, produite par Sonia Kronlund depuis 2002."),
    "LSD, la série documentaire": ("Service public (Radio France, France Culture)", "Série documentaire de France Culture : chaque semaine, un sujet en quatre épisodes."),
    "Le Code a changé": ("Service public (Radio France, France Inter)", "Podcast de Xavier de La Porte sur le numérique et ses effets sur nos vies."),
    "Une invention sans avenir": ("Production indépendante (Sans Avenir Productions)", "Podcast de cinéma de Raphaël Jaudon et Robin Cauche, lecture politique des films, y compris des classiques."),
    "Parasite": ("Podcast indépendant", "Podcast de critique de l'actualité du cinéma animé par Sacha Béhar avec des critiques de plusieurs rédactions."),
    # --- Observatoire Bolloré ---
    "CNews": ("Groupe Canal+ (contrôlé par Vincent Bolloré)", "Ancienne i>Télé, transformée après la grève de 2016 et la reprise par Bolloré. Chaîne d'opinion classée à droite et à l'extrême droite par de nombreux observateurs ; plusieurs fois sanctionnée par l'Arcom."),
    "Europe 1": ("Lagardère, groupe Bolloré (contrôlé depuis 2021)", "Radio généraliste fondée en 1955. Depuis 2021, ligne éditoriale rapprochée de CNews, programmes et chroniqueurs partagés."),
    "JDD": ("Lagardère (contrôlé par Vincent Bolloré)", "Journal du Dimanche, fondé en 1948. En 2023, la nomination de Geoffroy Lejeune (ex-Valeurs actuelles) provoque 40 jours de grève et le départ de la quasi-totalité de la rédaction."),
    "JDNews": ("Lagardère (contrôlé par Vincent Bolloré)", "Magazine lancé en 2024 dans le giron du JDD."),
    "Capital": ("Prisma Media, groupe Bolloré (racheté via Vivendi en 2021)", "Magazine économique. Prisma (Geo, Voici, Femme actuelle…) a supprimé près de 40 % de ses effectifs après la reprise."),
    "Frontières": ("Participation de Lagardère (groupe Bolloré)", "Magazine de droite identitaire, consacré notamment à l'immigration."),
    "Front populaire": ("Participation de Lagardère (groupe Bolloré)", "Revue souverainiste fondée en 2020 par Michel Onfray."),
    "L'Infiltré": ("Lagardère (groupe Bolloré)", "Média né du rapprochement entre Lagardère et Frontières."),
}

def fiches(sources):
    """Fiches des médias présents, avec un lien de vérification."""
    out = {}
    for s in sources:
        if s in M:
            proprio, texte = M[s]
            out[s] = {"p": proprio, "x": texte}
    return out
