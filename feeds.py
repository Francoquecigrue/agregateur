"""Liste des flux suivis. Ajoute, retire ou commente des lignes librement.

Chaque flux : (média, rubrique, URL).
"""

FEEDS = [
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
]
