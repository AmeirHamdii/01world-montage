"""Stock library: local files first, then free no-key sources (Wikimedia Commons, Openverse). Everything cached."""
from __future__ import annotations
import hashlib, json, re, urllib.parse, urllib.request
from pathlib import Path
from .common import CACHE, ROOT, log

UA = {"User-Agent": "01world-montage (contact via github.com/AmeirHamdii)"}
LOCAL_DIRS = [ROOT / "library", Path.home() / "01world-library"]
STOCK_DIR = CACHE / "stock"
STOCK_DIR.mkdir(parents=True, exist_ok=True)

# Arabic (Egyptian + MSA) marketing / tech words to English search terms. Extend in library/keywords.yaml
AR_EN = {
    "تسويق": "marketing team meeting", "اعلان": "advertising billboard", "إعلان": "advertising billboard", "اعلانات": "advertising",
    "اعلانات": "advertising", "سوشيال": "social media smartphone", "ميديا": "social media", "فيديو": "video camera filming",
    "تصوير": "photographer camera", "مصور": "photographer", "كاميرا": "camera", "برمجة": "programming code laptop",
    "كود": "source code screen", "موقع": "website design", "مواقع": "website design", "تطبيق": "mobile app smartphone",
    "ذكاء": "artificial intelligence robot", "الذكاء": "artificial intelligence robot", "روبوت": "robot", "مطعم": "restaurant kitchen",
    "قهوة": "coffee cup", "كافيه": "coffee shop", "برجر": "hamburger", "اكل": "food", "أكل": "food", "عميل": "business handshake",
    "عملاء": "customers business", "مبيعات": "sales chart", "ارباح": "profit growth chart", "أرباح": "profit growth chart",
    "نمو": "growth chart", "فلوس": "money banknotes", "مال": "money", "شركة": "office building", "شركات": "office building",
    "فريق": "team work office", "اجتماع": "business meeting", "موبايل": "smartphone", "هاتف": "smartphone", "لابتوب": "laptop",
    "كمبيوتر": "computer desk", "تصميم": "graphic design", "لوجو": "logo design", "هوية": "brand identity", "براند": "brand",
    "علامة": "brand logo", "فكرة": "light bulb idea", "افكار": "light bulb idea", "أفكار": "light bulb idea", "وقت": "clock time",
    "ساعة": "clock", "مدينة": "city skyline", "القاهرة": "Cairo skyline", "مصر": "Egypt Cairo", "اهرامات": "pyramids Giza",
    "عالم": "earth globe", "العالم": "earth globe", "كوكب": "planet earth", "نجاح": "success trophy", "هدف": "target goal",
    "استراتيجية": "strategy chess", "خطة": "planning notebook", "بيانات": "data analytics dashboard", "تحليل": "analytics dashboard",
    "امن": "security lock", "حماية": "security lock", "سرعة": "speed motion", "صاروخ": "rocket launch", "اطلاق": "rocket launch",
    "إطلاق": "rocket launch", "بداية": "sunrise", "مستقبل": "future technology", "تكنولوجيا": "technology", "رقمي": "digital technology",
    "اون لاين": "online shopping", "متجر": "online store", "شراء": "shopping", "ريلز": "smartphone video", "تيك توك": "smartphone video",
    "يوتيوب": "video camera", "منصات": "social media", "محتوى": "content creator", "مونتاج": "video editing timeline",
    "صوت": "microphone studio", "بودكاست": "podcast microphone", "موسيقى": "music headphones", "قصة": "storytelling book",
}


def _norm_ar(w: str) -> str:
    w = re.sub(r"[\u064B-\u0652ـ]", "", w)
    return w.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه") if False else re.sub(r"[\u064B-\u0652ـ]", "", w)


def load_custom_keywords():
    p = ROOT / "library" / "keywords.yaml"
    if p.exists():
        try:
            import yaml
            AR_EN.update(yaml.safe_load(p.read_text(encoding="utf-8")) or {})
        except Exception as e:
            log(f"keywords.yaml ignored ({type(e).__name__}: {e})")


def extract_query(text: str):
    """Pick an English stock query from an Arabic/English sentence. Explicit [stock: foo bar] wins."""
    m = re.search(r"\[stock:\s*([^\]]+)\]", text)
    if m:
        return m.group(1).strip()
    load_custom_keywords()
    hits = []
    for tok in re.findall(r"[\w\u0600-\u06FF]+", text):
        t = _norm_ar(tok)
        for cand in (t, re.sub(r"^(وال|بال|لل|ال|و|ب|ل)", "", t)):
            if cand in AR_EN:
                hits.append(AR_EN[cand])
                break
    if hits:
        return hits[0]
    latin = [w for w in re.findall(r"[A-Za-z]{4,}", text)]
    return " ".join(latin[:3]) or None


def _get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=timeout).read()


def _download(url, ext):
    p = STOCK_DIR / (hashlib.sha1(url.encode()).hexdigest()[:16] + ext)
    if not p.exists():
        p.write_bytes(_get(url, 60))
    return p


def _local(query):
    toks = [t for t in re.findall(r"[a-z\u0600-\u06FF0-9]+", query.lower()) if len(t) > 2]
    best, score = None, 0
    for d in LOCAL_DIRS:
        if not d.exists():
            continue
        for f in d.rglob("*"):
            if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".mp4", ".mov", ".webm", ".mkv"):
                name = f.stem.lower()
                sc = sum(1 for t in toks if t in name)
                if sc > score:
                    best, score = f, sc
    if best:
        kind = "video" if best.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv") else "image"
        return {"path": best, "kind": kind, "credit": "local library", "query": query}
    return None


def _wikimedia(query, kind="image", min_w=900):
    ft = "bitmap" if kind == "image" else "video"
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{query} filetype:{ft}",
        "gsrnamespace": 6, "gsrlimit": 12, "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1600 if kind == "image" else ""})
    data = json.loads(_get("https://commons.wikimedia.org/w/api.php?" + q))
    pages = sorted((data.get("query", {}).get("pages", {})).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        mime = ii.get("mime", "")
        if kind == "image" and (mime not in ("image/jpeg", "image/png") or ii.get("width", 0) < min_w):
            continue
        if kind == "video" and not mime.startswith(("video/", "application/ogg")):
            continue
        meta = ii.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "")
        if lic and not re.match(r"(CC|Public|PD|Pexels|GFDL)", lic, re.I):
            continue
        url = ii.get("thumburl") if kind == "image" else ii.get("url")
        if not url:
            continue
        artist = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "unknown"))
        ext = ".jpg" if kind == "image" else (".webm" if "webm" in mime else ".ogv")
        try:
            path = _download(url, ext)
        except Exception as e:
            log(f"stock download failed: {e}")
            continue
        return {"path": path, "kind": kind, "credit": f"{p['title']} by {artist} ({lic}) via Wikimedia Commons", "query": query}
    return None


def _openverse(query):
    q = urllib.parse.urlencode({"q": query, "page_size": 10, "license_type": "commercial", "size": "large"})
    data = json.loads(_get("https://api.openverse.org/v1/images/?" + q))
    for r in data.get("results", []):
        if r.get("width", 0) >= 900 and (r.get("filetype") in ("jpg", "jpeg", "png")):
            try:
                path = _download(r["url"], ".jpg")
            except Exception as e:
                log(f"openverse download failed: {e}")
                continue
            return {"path": path, "kind": "image", "credit": f"{r.get('title','')} by {r.get('creator','?')} ({r.get('license','')}) via Openverse", "query": query}
    return None


def find(query: str, prefer="image"):
    """Return dict(path, kind, credit, query) or None. Never raises on network trouble."""
    if not query:
        return None
    r = _local(query)
    if r:
        return r
    key = STOCK_DIR / ("q-" + hashlib.sha1((prefer + query).encode()).hexdigest()[:16] + ".json")
    if key.exists():
        d = json.loads(key.read_text())
        if d and Path(d["path"]).exists():
            d["path"] = Path(d["path"])
            return d
        if d is None:
            return None
    res = None
    for fn in ([lambda: _wikimedia(query, "video")] if prefer == "video" else []) + [lambda: _wikimedia(query, "image"), lambda: _openverse(query)]:
        try:
            res = fn()
        except Exception as e:
            log(f"stock source error: {type(e).__name__}: {e}")
        if res:
            break
    key.write_text(json.dumps(None if not res else {**res, "path": str(res["path"])}))
    return res
