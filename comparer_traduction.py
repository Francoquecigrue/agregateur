"""Comparaison ponctuelle : Argos (nl→en→fr) contre Opus-MT direct (nl→fr) sur des titres réels."""
import time
import feedparser
from collecte import USER_AGENT, clean_summary
from traduction import translate_texts, short_summary

textes = []
for url in ("https://www.vrt.be/vrtnws/nl.rss.articles.xml", "https://www.standaard.be/rss", "https://www.hln.be/home/rss.xml"):
    d = feedparser.parse(url, agent=USER_AGENT)
    for e in d.entries[:6]:
        textes.append(e.get("title", "").strip())
    for e in d.entries[:2]:
        r = short_summary(clean_summary(e.get("summary")))
        if r:
            textes.append(r)
textes = [t for t in textes if t]

t0 = time.time()
argos = translate_texts(textes, {}, "nl")
print(f"Argos : {time.time() - t0:.1f} s")

from transformers import MarianMTModel, MarianTokenizer
resultats = {}
for nom in ("Helsinki-NLP/opus-mt-nl-fr", "Helsinki-NLP/opus-mt-tc-big-nl-fr"):
    try:
        t0 = time.time()
        tok = MarianTokenizer.from_pretrained(nom)
        mod = MarianMTModel.from_pretrained(nom)
        out = []
        for i in range(0, len(textes), 8):
            b = tok(textes[i:i + 8], return_tensors="pt", padding=True, truncation=True)
            out += tok.batch_decode(mod.generate(**b, num_beams=4, max_new_tokens=256), skip_special_tokens=True)
        resultats[nom] = out
        print(f"{nom} : {time.time() - t0:.1f} s")
    except Exception as exc:
        print(f"{nom} : indisponible ({str(exc)[:120]})")

for i, t in enumerate(textes):
    print("\n#", i + 1, "NL  :", t)
    print("   ARGOS:", argos[i] if isinstance(argos, list) else argos.get(t))
    for nom, out in resultats.items():
        print("   " + nom.split("/")[-1] + ":", out[i])
