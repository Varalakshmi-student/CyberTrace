"""Language detection for ALL languages: by writing system (Indian scripts, Arabic, Chinese, Korean ...) and, for Latin script,
by common-word evidence (English, Spanish, French, German, Portuguese, Italian, Indonesian/Malay, Turkish, Dutch and romanised Hindi 'Hinglish').
Unknown languages are kept as 'Other' instead of being forced into English."""
import re
from collections import Counter

SCRIPTS = [(0x900, 0x97F, "Hindi/Devanagari"), (0x980, 0x9FF, "Bengali"), (0xA00, 0xA7F, "Punjabi"), (0xA80, 0xAFF, "Gujarati"),
           (0xB00, 0xB7F, "Odia"), (0xB80, 0xBFF, "Tamil"), (0xC00, 0xC7F, "Telugu"), (0xC80, 0xCFF, "Kannada"), (0xD00, 0xD7F, "Malayalam"),
           (0xE00, 0xE7F, "Thai"), (0x600, 0x6FF, "Arabic/Urdu/Persian"), (0x590, 0x5FF, "Hebrew"), (0x400, 0x4FF, "Russian/Cyrillic"),
           (0x370, 0x3FF, "Greek"), (0x3040, 0x30FF, "Japanese"), (0xAC00, 0xD7AF, "Korean"), (0x4E00, 0x9FFF, "Chinese")]

STOP = {
    "English": "the and is are to of in for with this that on it you we not have has was be at by from they will can".split(),
    "Spanish": "el la los las de que y en un una es por con para su al lo como más pero muy está son".split(),
    "French": "le la les des du de et est un une que qui pour dans pas sur avec vous nous ce sont très".split(),
    "German": "der die das und ist nicht mit ein eine zu den von für auf sie ich wir auch sind nur".split(),
    "Portuguese": "o a os as de que e em um uma não para com por mais você está são muito".split(),
    "Italian": "il la di che e un una per con non sono del della le gli più molto".split(),
    "Indonesian/Malay": "yang dan di ke dari untuk dengan ini itu tidak akan pada adalah saya kami sangat".split(),
    "Turkish": "ve bir bu için ile çok değil olarak gibi daha ama".split(),
    "Dutch": "de het een en van is niet met voor op zijn dat ook maar".split(),
    "Hinglish": "hai hain nahi nahin kya aur mein main ko ka ki ke se par bahut acha accha achha kaise kar karo tum aap hum yeh ye woh tha thi lekin abhi bhai yaar paisa jaldi turant".split(),
}
STOP = {k: set(v) for k, v in STOP.items()}

def detect_language(text):
    """-> 'English', 'Hinglish', 'Spanish', ..., a script name such as 'Kannada', or 'Other' (numbers, emoji, too short)."""
    c = Counter()
    for ch in text:
        o = ord(ch)
        for lo, hi, name in SCRIPTS:
            if lo <= o <= hi: c[name] += 1; break
        else:
            if ch.isalpha() and o < 0x250: c["Latin"] += 1
    if not c: return "Other"
    top, n = c.most_common(1)[0]
    if top != "Latin":
        if c.get("Japanese"): return "Japanese"        # Japanese text mixes kana with Han characters
        return top
    toks = re.findall(r"[a-zA-Zà-ÿçğışöü]+", text.lower())
    score = {lang: sum(1 for t in toks if t in words) for lang, words in STOP.items()}
    best = max(score, key=lambda k: (score[k], k == "English"))
    if score[best] < 2: return "English" if len(toks) < 6 or score["English"] >= 1 else "Other"
    return best

def is_english(language): return language in ("English", "Other")
