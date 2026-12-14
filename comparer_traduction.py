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

import re
def guillemets(t):
    return re.sub(r"[“”„«»]", '"', re.sub(r"[‘’‚]", "'", t))
t0 = time.time()
argos = translate_texts([guillemets(t) for t in textes], {}, "nl")
print(f"Argos (guillemets droits) : {time.time() - t0:.1f} s")

from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
resultats = {}
for nom in ("facebook/nllb-200-distilled-600M", "facebook/nllb-200-distilled-1.3B"):
    try:
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(nom, src_lang="nld_Latn")
        mod = AutoModelForSeq2SeqLM.from_pretrained(nom)
        fr = tok.convert_tokens_to_ids("fra_Latn")
        out = []
        for i in range(0, len(textes), 8):
            b = tok([guillemets(t) for t in textes[i:i + 8]], return_tensors="pt", padding=True, truncation=True)
            out += tok.batch_decode(mod.generate(**b, forced_bos_token_id=fr, num_beams=4, max_new_tokens=300), skip_special_tokens=True)
        resultats[nom] = out
        print(f"{nom} : {time.time() - t0:.1f} s")
    except Exception as exc:
        print(f"{nom} : indisponible ({str(exc)[:120]})")

for i, t in enumerate(textes):
    print("\n#", i + 1, "NL  :", t)
    print("   ARGOS:", argos[i] if isinstance(argos, list) else argos.get(t))
    for nom, out in resultats.items():
        print("   " + nom.split("/")[-1] + ":", out[i])
