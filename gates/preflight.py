#!/usr/bin/env python3
"""Publish lock. Nothing is published unless ALL gates pass for the exact current post.json.
Required in posts/<id>/:
  gate_text.json   pass=true            (gates/text_gate.py)
  ketabi.md        "نمره: A" + "sha: <sha>"   (Ketabi editorial review on the final text)
  studio.md        "حکم: PASS" + "sha: <sha>"  (studio / persona / cognitive review on the final text)
  gate_visual.json pass=true            (gates/visual_gate.py, after render)
  render_report.json
<sha> = first 12 hex of sha256(post.json bytes). Any edit to post.json after review invalidates the reviews.
Usage: python3 gates/preflight.py posts/<id>/   -> prints sha; exit 0 = cleared to publish
"""
import hashlib, json, re, sys, pathlib

def main(d):
    d = pathlib.Path(d); fails = []
    sha = hashlib.sha256((d / "post.json").read_bytes()).hexdigest()[:12]
    for g in ("gate_text.json", "gate_visual.json"):
        f = d / g
        if not f.exists() or not json.loads(f.read_text()).get("pass"): fails.append(f"{g} missing or failing")
    for name, verdict in (("ketabi.md", r"نمره:\s*A\b"), ("studio.md", r"حکم:\s*PASS\b")):
        f = d / name
        if not f.exists(): fails.append(f"{name} missing"); continue
        t = f.read_text()
        if not re.search(verdict, t): fails.append(f"{name}: verdict not passing")
        if f"sha: {sha}" not in t: fails.append(f"{name}: reviewed a different version (need sha: {sha})")
    # reviews must be newer than nothing changed after: images must be newer than post.json
    imgs = sorted(d.glob("slide-*.jpg"))
    if not imgs or min(i.stat().st_mtime for i in imgs) < (d / "post.json").stat().st_mtime - 1:
        fails.append("slides older than post.json — re-render")
    print(json.dumps({"sha": sha, "cleared": not fails, "fails": fails}, ensure_ascii=False, indent=1))
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
