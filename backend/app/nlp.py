"""Sentiment, emotion and sarcasm.
Uses Hugging Face Transformers when installed (pip install -r requirements-ai.txt), else a lexicon fallback."""
import re, threading
from .config import CFG
from .lang import detect_language, is_english

POS = set("good great love excellent amazing happy win best thanks thank secure safe fixed resolved proud awesome helpful improved success congrats nice better".split())
NEG = set("bad worst hate terrible scam fraud fake hack hacked breach leak leaked stolen attack angry fail failed broken danger dangerous threat risk lost victim ransomware malware phishing".split())
NEGATORS = {"not", "no", "never", "dont", "don't", "isn't", "wasn't", "cannot", "can't"}
EMO = {
    "joy": set("happy love great amazing congrats awesome proud nice celebrate win".split()),
    "anger": set("angry hate worst furious outrage scam fraud cheat stolen".split()),
    "fear": set("hack hacked breach leak danger threat risk attack ransomware urgent warning panic".split()),
    "sadness": set("sad lost victim sorry unfortunately cry broken fail failed".split()),
    "surprise": set("shocking wow unbelievable suddenly breaking sudden".split()),
}
SARCASM_CUES = ["yeah right", "oh great", "oh wow", "sure, because", "as if", "thanks a lot", "what a surprise", "totally worth", "love how", "just what i needed", "genius idea"]
URL_RE = re.compile(r"https?://[^\s)>\]]+", re.I)

def words(t): return re.findall(r"[a-zA-Z']+", t.lower())

def lex_sentiment(text):
    w = words(text); s = 0; hits = 0
    for i, x in enumerate(w):
        v = 1 if x in POS else -1 if x in NEG else 0
        if v:
            if i and w[i-1] in NEGATORS: v = -v
            s += v; hits += 1
    score = max(-1, min(1, s / max(1, hits) * min(1, hits / 2 + .25))) if hits else 0
    return round(score, 2)

def label_of(score): return "positive" if score > .15 else "negative" if score < -.15 else "neutral"

def lex_emotions(text):
    w = set(words(text)); return {e: 1.0 for e, k in EMO.items() if w & k}

def lex_sarcasm(text):
    low = text.lower(); hit = any(c in low for c in SARCASM_CUES)
    return 0.6 if hit else 0.0

def script_lang(text):
    """Dominant script of a post (language statistics, and routing of non-English text to the multilingual model)."""
    from collections import Counter
    c = Counter()
    for ch in text:
        o = ord(ch)
        if 0x900 <= o <= 0x97F: c["Hindi/Devanagari"] += 1
        elif 0xC80 <= o <= 0xCFF: c["Kannada"] += 1
        elif 0xB80 <= o <= 0xBFF: c["Tamil"] += 1
        elif 0xC00 <= o <= 0xC7F: c["Telugu"] += 1
        elif 0x600 <= o <= 0x6FF: c["Arabic"] += 1
        elif 0x400 <= o <= 0x4FF: c["Cyrillic"] += 1
        elif ch.isalpha(): c["Latin/English"] += 1
    return c.most_common(1)[0][0] if c else "Other"

# Basic keyword fallback for other languages (used only when the Hugging Face models are not available)
MULTI_LEX = {
    "Hinglish": ("acha accha achha badhiya mast shandar zabardast pyaar khush dhanyavad shukriya".split(), "bura kharab bekar dhokha chor galat dukh gussa nafrat".split()),
    "Hindi/Devanagari": ("अच्छा बढ़िया शानदार धन्यवाद खुश प्यार".split(), "बुरा खराब धोखा गलत दुख गुस्सा नफरत".split()),
    "Spanish": ("bueno genial excelente feliz gracias bien mejor".split(), "malo terrible peor odio estafa fraude problema triste".split()),
    "French": ("bon super excellent heureux merci bien génial".split(), "mauvais terrible pire déteste arnaque fraude triste".split()),
    "German": ("gut super toll danke glücklich besser".split(), "schlecht schrecklich hasse betrug traurig schlimm".split()),
    "Portuguese": ("bom ótimo excelente feliz obrigado melhor".split(), "ruim terrível pior odeio golpe fraude triste".split()),
}

def lex_sentiment_multi(text, language):
    pos, neg = MULTI_LEX[language]; toks = re.findall(r"\w+", text.lower())
    s = sum(1 for t in toks if t in pos) - sum(1 for t in toks if t in neg)
    return max(-1.0, min(1.0, s / 2))

def clean_for_model(t):
    t = URL_RE.sub("http", t); t = re.sub(r"@\w+", "@user", t); return t.strip()[:600]

class NLP:
    """state: idle -> loading -> ready (Hugging Face) | fallback (keyword method).
    While models load in the background, analyze() answers instantly with the keyword method."""
    def __init__(self):
        self.hf = None; self.multi = None; self.state = "idle"; self._lock = threading.Lock()
        self.info = {"engine": "lexicon", "note": "Keyword fallback"}

    def info_now(self):
        i = dict(self.info); i["state"] = self.state; i["multilingual"] = bool(self.multi); return i

    def start_background_load(self, on_ready=None):
        """Load models in a thread so the app answers immediately; on_ready() runs once real models are usable."""
        with self._lock:
            if self.state != "idle": return None
            self.state = "loading"
        def work():
            self._load_models()
            if self.state == "ready" and on_ready:
                try: on_ready()
                except Exception: pass
        t = threading.Thread(target=work, daemon=True); t.start(); return t

    def _load_models(self):
        if CFG.NLP_BACKEND == "lexicon":
            self.state = "fallback"; self.info = {"engine": "lexicon", "note": "Keyword method selected (NLP_BACKEND=lexicon)"}; return
        try:
            from transformers import pipeline
            kw = dict(top_k=None, truncation=True, max_length=256)
            hf = {"sent": pipeline("text-classification", model=CFG.HF_SENTIMENT, **kw),
                  "emo": pipeline("text-classification", model=CFG.HF_EMOTION, **kw),
                  "irony": pipeline("text-classification", model=CFG.HF_IRONY, **kw)}
            self.hf = hf; self.state = "ready"
            self.info = {"engine": "huggingface", "models": [CFG.HF_SENTIMENT, CFG.HF_EMOTION, CFG.HF_IRONY]}
        except Exception as e:
            self.hf = None; self.state = "fallback"
            self.info = {"engine": "lexicon", "note": f"Hugging Face not available ({type(e).__name__}); using keyword fallback"}
            return
        if CFG.HF_MULTILINGUAL:                      # loaded last so the English models are usable straight away
            try:
                from transformers import pipeline
                self.multi = pipeline("text-classification", model=CFG.HF_MULTI, top_k=None, truncation=True, max_length=256)
                self.info["models"].append(CFG.HF_MULTI)
            except Exception as e:
                self.multi = None; self.info["multilingual_note"] = f"Multilingual model not available ({type(e).__name__})"

    def analyze(self, texts):
        """-> list of {sentiment, sentiment_label, emotions, sarcasm, engine} aligned with texts"""
        if self.state == "ready" and self.hf:
            try: return self._hf(texts)
            except Exception as e:
                self.info = {"engine": "lexicon", "note": f"Hugging Face failed at run time ({type(e).__name__}); using fallback"}
                self.hf = None; self.state = "fallback"
        out = []
        for t in texts:
            lg = detect_language(t)
            if lg in MULTI_LEX:       # basic keyword support for other languages
                s = lex_sentiment_multi(t, lg)
                out.append({"sentiment": s, "sentiment_label": label_of(s), "emotions": {}, "sarcasm": 0.0, "engine": "lexicon-multilingual"}); continue
            s = lex_sentiment(t)
            out.append({"sentiment": s, "sentiment_label": label_of(s), "emotions": lex_emotions(t), "sarcasm": lex_sarcasm(t), "engine": "lexicon"})
        return out

    def _scored(self, res):
        d = {x["label"].lower(): x["score"] for x in res}
        score = round(d.get("positive", 0) - d.get("negative", 0), 2); top = max(d, key=d.get) if d else "neutral"
        return score, (top if top in ("positive", "negative", "neutral") else label_of(score))

    def _hf(self, texts):
        clean = [clean_for_model(t) or "." for t in texts]
        non_en = [not is_english(detect_language(t)) for t in texts]
        en_idx = [i for i, x in enumerate(non_en) if not (x and self.multi)]
        ml_idx = [i for i, x in enumerate(non_en) if x and self.multi]
        out = [None] * len(texts)
        if en_idx:
            sub = [clean[i] for i in en_idx]
            sent = self.hf["sent"](sub, batch_size=16); emo = self.hf["emo"](sub, batch_size=16); iro = self.hf["irony"](sub, batch_size=16)
            for i, s, e, r in zip(en_idx, sent, emo, iro):
                score, label = self._scored(s)
                emotions = {x["label"].lower(): round(x["score"], 2) for x in e if x["score"] >= .25 and x["label"].lower() != "neutral"}
                sar = next((x["score"] for x in r if x["label"].lower() in ("irony", "label_1")), 0.0)
                out[i] = {"sentiment": score, "sentiment_label": label, "emotions": emotions, "sarcasm": round(sar, 2), "engine": "huggingface"}
        if ml_idx:    # the emotion and sarcasm models are English-only, so other languages get sentiment only
            res = self.multi([clean[i] for i in ml_idx], batch_size=16)
            for i, s in zip(ml_idx, res):
                score, label = self._scored(s)
                out[i] = {"sentiment": score, "sentiment_label": label, "emotions": {}, "sarcasm": 0.0, "engine": "huggingface-multilingual"}
        return out
