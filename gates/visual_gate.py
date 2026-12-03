#!/usr/bin/env python3
"""G3-mechanical: rendered-slide gate (studio + Instagram spec). Necessary, not sufficient:
the studio/persona review (posts/<id>/studio.md, verdict PASS) and a slide-by-slide visual read are also required.
Usage: python3 gates/visual_gate.py posts/<id>/  -> exit 0 PASS, 1 FAIL
"""
import json, sys, pathlib
from PIL import Image, ImageStat

def lum(c):
    def ch(v):
        v /= 255; return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c; return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)

def main(d):
    d = pathlib.Path(d); fails = []
    slides = sorted(d.glob("slide-*.jpg"))
    post = json.loads((d / "post.json").read_text())
    if len(slides) != len(post["slides"]): fails.append("slide count mismatch")
    if not 3 <= len(slides) <= 10: fails.append("carousel must have 3–10 slides")
    for s in slides:
        im = Image.open(s)
        if im.size != (1080, 1350): fails.append(f"{s.name}: size {im.size} != 1080x1350 (4:5)")
        if s.stat().st_size > 8 * 1024 * 1024: fails.append(f"{s.name}: > 8MB")
        if im.mode != "RGB": fails.append(f"{s.name}: not RGB JPEG")
        # safe zones: Instagram grid crops 4:5 to 3:4 center; keep top/bottom 70px free of content except footer/logo
        g = im.convert("L"); w, h = g.size
        ink = g.point(lambda v: 255 if v < 120 else 0)
        bbox = ink.getbbox()
        if bbox and (bbox[0] < 60 or bbox[2] > w - 60): fails.append(f"{s.name}: ink within 60px of side edge")
    # contrast of palette (ink on cream, blue on cream) — WCAG AA large text >= 3, body >= 4.5
    cream, inkc, blue, muted = (244, 239, 230), (11, 11, 11), (40, 94, 168), (107, 100, 88)
    def cr(a, b):
        la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + 0.05) / (lb + 0.05)
    if cr(inkc, cream) < 7: fails.append("ink/cream contrast < 7")
    if cr(blue, cream) < 4.5: fails.append("blue/cream contrast < 4.5")
    if cr(muted, cream) < 4.5: fails.append("muted/cream contrast < 4.5")
    rr = json.loads((d / "render_report.json").read_text())
    for r in rr:
        if r["overflow"]: fails.append(f"slide {r['slide']}: text overflow / out of frame")
        if r["min_font"] < 30: fails.append(f"slide {r['slide']}: font {r['min_font']}px < 30px (phone legibility)")
        if not r["fonts_loaded"]: fails.append(f"slide {r['slide']}: Vazirmatn not loaded")
    res = {"gate": "G3-visual", "pass": not fails, "fails": fails}
    (d / "gate_visual.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
