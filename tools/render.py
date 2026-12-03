#!/usr/bin/env python3
"""Qarain carousel renderer.
Usage: python3 tools/render.py posts/<id>/post.json
post.json: {"id": "...", "slides": [{"kind": "cover|text|question|verdict|lessons|cta", ...}]}
Writes posts/<id>/slide-NN.jpg (1080x1350, JPEG < 8MB).
"""
import json, sys, os, html, base64, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
CREAM, INK, BLUE, MUTED = "#F4EFE6", "#0B0B0B", "#285EA8", "#6B6458"
FOOT = "روایت آموزشی از یک رأی واقعی · مشاوره حقوقی نیست"

def font_css():
    out = []
    for w, f in [(400, "Regular"), (500, "Medium"), (700, "Bold"), (800, "ExtraBold"), (900, "Black")]:
        p = (ROOT / "fonts" / f"Vazirmatn-{f}.ttf").as_uri()
        out.append(f"@font-face{{font-family:Vaz;font-weight:{w};src:url('{p}')}}")
    return "\n".join(out)

def e(t):
    return html.escape(t or "").replace("\n", "<br>")

def logo_tag(h=70):
    b = base64.b64encode((ROOT / "data" / "logo.png").read_bytes()).decode()
    return f'<img src="data:image/png;base64,{b}" style="height:{h}px">'

def slide_html(s, idx, total, case_no):
    k = s.get("kind", "text")
    tag = f'<div class="tag"><span class="dot"></span>{e(s.get("tag",""))}</div>' if s.get("tag") else ""
    if k == "cover":
        body = f'''<div class="case">پرونده‌ی {e(case_no)}</div>
        <div class="h1">{e(s["title"])}</div>
        <div class="sub">{e(s.get("sub",""))}</div>
        <div class="swipe">ورق بزنید ←</div>'''
    elif k == "question":
        opts = "".join(f'<div class="opt"><b>{e(o[0])}</b><span>{e(o[1])}</span></div>' for o in s["options"])
        body = f'{tag}<div class="h2">{e(s["title"])}</div>{opts}<div class="sub small">{e(s.get("sub",""))}</div>'
    elif k == "verdict":
        body = f'{tag}<div class="label">رأی نهایی</div><div class="quote">{e(s["text"])}</div><div class="sub small">{e(s.get("sub",""))}</div>'
    elif k == "lessons":
        items = "".join(f'<div class="li"><span class="dot"></span><span>{e(x)}</span></div>' for x in s["items"])
        body = f'{tag}<div class="h2">{e(s["title"])}</div>{items}'
    elif k == "cta":
        body = f'''<div class="h2">{e(s["title"])}</div><div class="sub">{e(s.get("sub",""))}</div>
        <div class="logo">{logo_tag(120)}</div><div class="brand">امانت‌دار ملک شما در ایران · qarain.ir</div>'''
    else:
        body = f'{tag}<div class="h2">{e(s.get("title",""))}</div><div class="p">{e(s.get("text",""))}</div>'
    foot = "" if k == "cta" else f'<div class="foot"><span>{FOOT}</span><span>{idx}/{total}</span></div>'
    head = "" if k in ("cta",) else f'<div class="head">{logo_tag(46)}</div>'
    return f'''<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>
{font_css()}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;background:{CREAM};color:{INK};font-family:Vaz;position:relative;overflow:hidden}}
.wrap{{position:absolute;inset:150px 96px 150px 96px;display:flex;flex-direction:column;justify-content:center;gap:40px}}
.head{{position:absolute;top:64px;right:96px}}
.case{{font-weight:700;font-size:40px;color:{BLUE}}}
.h1{{font-weight:900;font-size:92px;line-height:1.35}}
.h2{{font-weight:900;font-size:68px;line-height:1.4}}
.sub{{font-weight:500;font-size:40px;line-height:1.7;color:{MUTED}}}
.sub.small{{font-size:34px}}
.p{{font-weight:500;font-size:46px;line-height:1.8}}
.swipe{{font-weight:700;font-size:36px;color:{BLUE}}}
.tag{{font-weight:700;font-size:34px;color:{MUTED};display:flex;align-items:center;gap:16px}}
.dot{{display:inline-block;width:22px;height:22px;border-radius:50%;background:{BLUE};flex:none}}
.opt{{background:#fff;border-radius:28px;padding:34px 40px;font-size:44px;font-weight:700;display:flex;gap:26px;align-items:baseline}}
.opt b{{color:{BLUE};font-weight:900}}
.label{{font-weight:800;font-size:40px;color:{BLUE}}}
.quote{{font-weight:900;font-size:64px;line-height:1.55;border-right:14px solid {BLUE};padding-right:40px}}
.li{{display:flex;gap:28px;align-items:flex-start;font-size:44px;font-weight:600;line-height:1.7}}
.li .dot{{margin-top:26px}}
.logo{{margin-top:30px}}
.brand{{font-size:36px;font-weight:700;color:{MUTED}}}
.foot{{position:absolute;bottom:60px;right:96px;left:96px;display:flex;justify-content:space-between;font-size:26px;color:{MUTED};font-weight:500}}
</style></head><body>{head}<div class="wrap">{body}</div>{foot}</body></html>'''

def main(path):
    path = pathlib.Path(path).resolve()
    post = json.loads(path.read_text())
    slides = post["slides"]
    outdir = path.parent
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for i, s in enumerate(slides, 1):
            hp = outdir / f"_s{i}.html"
            hp.write_text(slide_html(s, i, len(slides), post.get("case_no", "")))
            pg.goto(hp.as_uri()); pg.wait_for_timeout(300)
            png = outdir / f"_s{i}.png"
            pg.screenshot(path=str(png))
            from PIL import Image
            Image.open(png).convert("RGB").save(outdir / f"slide-{i:02d}.jpg", quality=92)
            png.unlink(); hp.unlink()
        b.close()
    print("rendered", len(slides), "slides to", outdir)

if __name__ == "__main__":
    main(sys.argv[1])
