"""Comparaison ponctuelle : Argos (guillemets corrigés) contre NLLB 1.3B via CTranslate2, phrase par phrase."""
import shutil
import time
import feedparser
from collecte import USER_AGENT, clean_summary
import traduction as T

textes = []
for url in ("https://www.vrt.be/vrtnws/nl.rss.articles.xml", "https://www.standaard.be/rss", "https://www.hln.be/home/rss.xml",
            "https://www.demorgen.be/rss.xml"):
    d = feedparser.parse(url, agent=USER_AGENT)
    textes += [e.get("title", "").strip() for e in d.entries[:6]]
    textes += [T.short_summary(clean_summary(e.get("summary"))) for e in d.entries[:2]]
textes = [t for t in textes if t]

nllb = T.NLLB_DIR
cache_dir = nllb.with_name("nllb_tmp"); shutil.move(str(nllb), str(cache_dir))  # forcer Argos d'abord
t0 = time.time(); argos = T.translate_texts(textes, {}, "nl"); print(f"Argos : {time.time() - t0:.1f} s")
shutil.move(str(cache_dir), str(nllb))
t0 = time.time(); nl = T.translate_texts(textes, {}, "nl"); print(f"NLLB 1.3B int8 : {time.time() - t0:.1f} s pour {len(textes)} textes")
for i, t in enumerate(textes):
    print("\n#", i + 1, "NL   :", t)
    print("   ARGOS:", argos[i])
    print("   NLLB :", nl[i])
