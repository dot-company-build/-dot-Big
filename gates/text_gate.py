#!/usr/bin/env python3
"""G1-mechanical: deterministic Persian text gate for a post.json (Ketabi orthography + anti-AI + density).
A PASS here is necessary, never sufficient: the Ketabi editorial review (posts/<id>/ketabi.md, grade A) is also required.
Usage: python3 gates/text_gate.py posts/<id>/post.json  -> exit 0 PASS, 1 FAIL
"""
import json, re, sys, pathlib

BANNED = ["شایان ذکر است", "لازم به ذکر است", "در دنیای امروز", "در راستای", "به منظور", "در نهایت می‌توان گفت",
          "ما متعهد به ارائه", "به طور کلی", "نه فقط", "بلکه", "بیایید", "کلید طلایی", "سفری به", "در این پست",
          "جالب است بدانید", "بی‌نظیر", "فوق‌العاده", "منحصر به فرد", "تحول‌آفرین", "بهره‌گیری", "می‌باشد", "جهت ",
          "در خصوص", "نمودن", "خفن", "تضمین", "صددرصد", "۱۰۰٪"]
FORBIDDEN_TERMS = ["دادگاه تجدیدنظر", "تجدیدنظر"]          # owner rule: say «رأی نهایی»
FORMAL_MARKERS = [r"\bاست\b", r"می‌شود\b", r"می‌کند\b", r"نمی‌تواند\b", r"می‌دهد\b", r"\bداشت\b(?=\.|$)"]
COLLOQ_MARKERS = [r"می‌شه\b", r"می‌کنه\b", r"نمی‌تونه\b", r"می‌ده\b", r"\bرو\b", r"تموم", r"خونه"]
ZWNJ_MISSES = [r"(?<![\w‌])(ن?می) (?=[آ-ی])", r"(?<=[آ-ی]) (ها|های|تر|ترین)(?=[\s،.؟!]|$)", r"(?<=ه) (ای|ام|ات|اش|اید)\b"]
SLIDE_LIMITS = {"cover": 18, "text": 45, "question": 40, "verdict": 35, "lessons": 55, "cta": 25}

def words(t): return len(re.findall(r"\S+", t or ""))

def slide_text(s):
    parts = [s.get(k, "") for k in ("title", "sub", "text", "tag")]
    parts += [" ".join(o) for o in s.get("options", [])] + s.get("items", [])
    return "\n".join(p for p in parts if p)

def check_persian(label, t, out):
    if re.search("[يك]", t): out.append(f"{label}: Arabic ي/ك")
    if re.search(r"[آ-ی]\s*[,;?](?!\w)", t): out.append(f"{label}: Latin punctuation inside Persian")
    if re.search(r"(?<![A-Za-z/._@#-])[0-9]+(?![A-Za-z./])", re.sub(r"https?://\S+|qarain\.\w+|#\S+", "", t)):
        out.append(f"{label}: Latin digits in Persian prose")
    if re.search(r'"[^"]*[آ-ی][^"]*"', t): out.append(f"{label}: Latin quotes; use « »")
    for p in ZWNJ_MISSES:
        m = re.search(p, t)
        if m: out.append(f"{label}: missing ZWNJ near «{t[max(0,m.start()-8):m.end()+8]}»")
    for b in BANNED:
        if b in t: out.append(f"{label}: banned/AI-tell phrase «{b.strip()}»")
    for b in FORBIDDEN_TERMS:
        if b in t: out.append(f"{label}: forbidden term «{b}» (use «رأی نهایی»)")
    for sent in re.split(r"(?<=[.؟!])\s+|\n", t):
        if words(sent) > 30: out.append(f"{label}: sentence over 30 words")

def main(path):
    p = pathlib.Path(path); post = json.loads(p.read_text())
    fails, warns = [], []
    alltext = []
    for i, s in enumerate(post["slides"], 1):
        t = slide_text(s); alltext.append(t)
        check_persian(f"slide {i}", t, fails)
        lim = SLIDE_LIMITS.get(s.get("kind", "text"), 45)
        if words(t) > lim: fails.append(f"slide {i}: {words(t)} words > {lim} (cognitive load)")
    cap = post.get("caption", "")
    body = re.sub(r"#\S+", "", cap)
    check_persian("caption", body, fails)
    if len(cap) > 2200: fails.append("caption > 2200 chars")
    tags = re.findall(r"#\S+", cap)
    if len(tags) > 5: fails.append(f"{len(tags)} hashtags > 5")
    bank = json.loads((p.parents[2] / "gates" / "hashtags.json").read_text())
    allowed = {h for tier in bank["tiers"].values() for h in tier["tags"]}
    for h in tags:
        if h not in allowed: fails.append(f"hashtag {h} not in approved bank (gates/hashtags.json)")
    if tags and not any(h in bank["tiers"]["brand"]["tags"] for h in tags): fails.append("brand hashtag missing")
    emoji = re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", cap + "".join(alltext))
    if len(emoji) > 2: fails.append(f"{len(emoji)} emojis > 2")
    joined = "\n".join(alltext) + "\n" + body
    f = sum(len(re.findall(x, joined)) for x in FORMAL_MARKERS); c = sum(len(re.findall(x, joined)) for x in COLLOQ_MARKERS)
    reg = post.get("register", "محاوره مؤدبانه")
    if reg == "محاوره مؤدبانه" and f > 2: fails.append(f"register drift: {f} formal verb forms in a colloquial post")
    if reg == "رسمی" and c > 0: fails.append(f"register drift: {c} colloquial forms in a formal post")
    addr = post.get("address", "تو")
    if addr == "تو" and re.search(r"(?<![آ-ی])شما(?![آ-ی])|تون(?![آ-ی])", joined):
        fails.append("address drift: «شما» forms in a «تو» post (Ketabi: one voice per post)")
    if len(post.get("alt_texts", [])) != len(post["slides"]): fails.append("alt_texts count != slides")
    if post.get("pillar") == "پرونده" and "مشاوره حقوقی نیست" not in cap: fails.append("case disclaimer missing in caption")
    res = {"gate": "G1-text", "pass": not fails, "fails": fails, "warns": warns, "formal": f, "colloquial": c}
    (p.parent / "gate_text.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
