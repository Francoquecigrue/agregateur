"""Traduction néerlandais/anglais → français des titres et résumés, au moment de la collecte.

Moteur : modèles libres Argos Translate (néerlandais → anglais → français), exécutés
localement sur la machine de GitHub Actions avec CTranslate2. Aucun compte, aucune clé,
aucun service extérieur. Seuls les titres et résumés des flux sont traduits.

Les traductions déjà faites sont gardées dans un cache (traductions.json, publié avec le
site et relu à la collecte suivante) pour ne jamais retraduire le même texte.
"""

import hashlib
import io
import json
import re
import time
import urllib.request
import zipfile
from pathlib import Path

MODELS_DIR = Path(__file__).with_name(".modeles")
INDEX_URL = "https://raw.githubusercontent.com/argosopentech/argospm-index/main/index.json"
SUMMARY_LIMIT = 320   # on ne traduit que le début des résumés
TIMEOUT = 120

_translators = {}


def key(text):
    return ("v4" if nllb_available() else "v3") + hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; AgregateurPerso/0.1)"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()


def _download(src, dst):
    target = MODELS_DIR / f"{src}_{dst}"
    if (target / "ok").exists():
        return target
    index = json.loads(_get(INDEX_URL))
    pkg = next(p for p in index if p["from_code"] == src and p["to_code"] == dst)
    data = _get(pkg["links"][0])
    target.mkdir(parents=True, exist_ok=True)
    zipfile.ZipFile(io.BytesIO(data)).extractall(target)
    (target / "ok").write_text(pkg.get("package_version", ""))
    return target


def _load(src, dst):
    if (src, dst) in _translators:
        return _translators[(src, dst)]
    import ctranslate2
    import sentencepiece

    root = _download(src, dst)
    model_dir = next(p.parent for p in root.rglob("model.bin"))
    spm = next(root.rglob("sentencepiece.model"))
    pair = (ctranslate2.Translator(str(model_dir), device="cpu", inter_threads=2),
            sentencepiece.SentencePieceProcessor(model_file=str(spm)))
    _translators[(src, dst)] = pair
    return pair


def _run(src, dst, texts):
    translator, sp = _load(src, dst)
    tokens = [sp.encode(t, out_type=str) for t in texts]
    results = translator.translate_batch(tokens, beam_size=2, max_batch_size=32,
                                         max_decoding_length=256)
    out = []
    for r in results:
        text = sp.decode_pieces(r.hypotheses[0]).replace("▁", " ")
        out.append(re.sub(r"\s+", " ", text).strip())
    return out


NLLB_DIR = MODELS_DIR / "nllb"   # NLLB-200 1.3B (Meta), converti pour CTranslate2 par le workflow
NLLB_BUDGET = 240  # secondes de NLLB au plus par collecte
NLLB_CODES = {"nl": "nld_Latn", "en": "eng_Latn", "fr": "fra_Latn"}


def nllb_available():
    return (NLLB_DIR / "model.bin").exists()


def _run_nllb(src, texts):
    """Traduction directe vers le français avec NLLB, phrase par phrase."""
    if "nllb" not in _translators:
        import ctranslate2
        import sentencepiece
        _translators["nllb"] = (ctranslate2.Translator(str(NLLB_DIR), device="cpu", compute_type="int8"),
                                sentencepiece.SentencePieceProcessor(model_file=str(NLLB_DIR / "sentencepiece.bpe.model")))
    translator, sp = _translators["nllb"]
    tokens = [[NLLB_CODES[src]] + sp.encode(t, out_type=str) + ["</s>"] for t in texts]
    results = translator.translate_batch(tokens, target_prefix=[[NLLB_CODES["fr"]]] * len(texts), beam_size=4,
                                         max_batch_size=16, max_decoding_length=256, repetition_penalty=1.1)
    out = []
    for r in results:
        pieces = [p for p in r.hypotheses[0] if p != NLLB_CODES["fr"]]
        out.append(re.sub(r"\s+", " ", sp.decode_pieces(pieces).replace("▁", " ")).strip())
    return out


def straight_quotes(text):
    """Guillemets typographiques → droits : Argos les traduisait en points ou en phrases inventées."""
    return re.sub(r"[“”„«»]", '"', re.sub(r"[‘’‚]", "'", text))


def _sentences(text):
    """Découpe en phrases, et aussi aux deux-points : NLLB sautait parfois la partie avant « : »."""
    parts = re.split(r"(?<=[.!?])\s+|(?<=\S):\s+", text.strip())
    return [p for p in parts if p]


def _join(text, translated):
    """Recolle les morceaux traduits avec les séparateurs d'origine (espace ou deux-points)."""
    seps = [": " if ":" in m.group(0) else " " for m in re.finditer(r"(?<=[.!?])\s+|(?<=\S):\s+", text.strip())]
    out = translated[0] if translated else ""
    for sep, piece in zip(seps, translated[1:]):
        out += sep + piece
    return out


def translate_texts(texts, cache, src="nl"):
    """Traduit une liste de textes (néerlandais ou anglais) en français, avec le cache."""
    todo = sorted({t for t in texts if t and key(t) not in cache})
    if todo:
        # découper en phrases : les modèles traduisent mieux des phrases courtes
        pieces = sorted({s for t in todo for s in _sentences(straight_quotes(t))})
        english = dict(zip(pieces, _run(src, "en", pieces))) if src != "en" else {p: p for p in pieces}
        french = dict(zip(pieces, _run("en", "fr", [english[p] for p in pieces])))
        if src == "nl" and nllb_available():
            # NLLB traduit mieux, mais il lui arrive d'omettre un morceau : dans ce cas, on garde Argos.
            # Budget de temps par collecte : le reste garde la traduction Argos.
            start = time.time()
            for i in range(0, len(pieces), 16):
                if time.time() - start > NLLB_BUDGET:
                    print(f"NLLB : budget atteint, {len(pieces) - i} morceaux laissés à Argos")
                    break
                lot = pieces[i:i + 16]
                for p, fr in zip(lot, _run_nllb(src, lot)):
                    if len(fr) >= 0.7 * len(french[p]):
                        french[p] = fr
        for t in todo:
            q = straight_quotes(t)
            cache[key(t)] = _join(q, [french[s] for s in _sentences(q)])
    return [cache.get(key(t), t) if t else t for t in texts]


def short_summary(text):
    if len(text) <= SUMMARY_LIMIT:
        return text
    cut = text[:SUMMARY_LIMIT].rsplit(" ", 1)[0]
    return cut + "…"


def translate_articles(articles, languages, cache):
    """Ajoute la traduction française aux articles des médias non francophones.

    Les champs originaux sont gardés dans « to » (titre) et « ro » (résumé).
    """
    total = 0
    for lang in ("nl", "en"):
        targets = [a for a in articles if languages.get(a["s"]) == lang and "to" not in a]
        if not targets:
            continue
        titles = [a["t"] for a in targets]
        summaries = [short_summary(a.get("r") or "") for a in targets]
        fr = translate_texts(titles + summaries, cache, lang)
        for a, t_fr, r_fr in zip(targets, fr[:len(targets)], fr[len(targets):]):
            a["to"], a["ro"] = a["t"], a.get("r")
            a["t"], a["r"], a["tr"] = t_fr, r_fr, lang
        total += len(targets)
    return total
