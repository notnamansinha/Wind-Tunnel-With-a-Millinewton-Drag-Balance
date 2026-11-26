"""Layout preview: the guide laid out like a published Instructables project page (cover, byline, step cards with a main
image + thumbnail strip, downloadable files). Neutral styling, no Instructables branding.
Output: 12_Instructables/Preview_Layout.html (images referenced from source/images/).  Run: python build_preview.py
"""
import html
import re
from pathlib import Path

import content as C
from build_page import nbsp, steps  # same text, same non-breaking-space rule

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "Preview_Layout.html"
ATT = HERE.parent / "attachments"

CSS = """
:root{--bg:#ffffff;--fg:#1b1b1b;--muted:#6b6b6b;--rule:#e2e2e2;--soft:#f6f6f6;--chip:#efefef;
--sans:"Open Sans","Segoe UI",system-ui,Arial,sans-serif;--mono:ui-monospace,Consolas,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141414;--fg:#ececec;--muted:#a0a0a0;--rule:#333;--soft:#1d1d1d;--chip:#262626;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#141414;--fg:#ececec;--muted:#a0a0a0;--rule:#333;--soft:#1d1d1d;--chip:#262626;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:var(--sans);font-size:16px;line-height:1.65}
.note{font-size:13px;color:var(--muted);text-align:center;padding:8px max(16px,env(safe-area-inset-right,0px)) 8px max(16px,env(safe-area-inset-left,0px));border-bottom:1px solid var(--rule)}
.page{max-width:860px;margin:0 auto;padding-block:28px 90px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font-size:clamp(26px,4vw,36px);line-height:1.2;margin:0 0 10px;font-weight:700;text-wrap:balance}
.by{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;font-size:14px;color:var(--muted);margin-bottom:18px}
.by b{color:var(--fg)}
.cover{width:100%;aspect-ratio:4/3;object-fit:cover;display:block;border-radius:4px;background:var(--soft)}
.toc{border:1px solid var(--rule);border-radius:4px;padding:12px 16px;margin:22px 0;font-size:14px}
.toc summary{cursor:pointer;font-weight:600}
.toc ul{columns:2;column-gap:28px;margin:10px 0 0;padding:0;list-style:none}.toc li{margin:3px 0;break-inside:avoid}
.toc a{color:var(--fg);text-decoration:none}.toc a:hover{text-decoration:underline}
section{margin-top:44px}
h2{font-size:24px;line-height:1.3;margin:0 0 14px;font-weight:700;text-wrap:balance}
.gal{margin:0 0 16px}
.gal .main{width:100%;max-height:560px;object-fit:contain;display:block;background:var(--soft);border-radius:4px;border:1px solid var(--rule)}
.thumbs{display:flex;gap:8px;overflow-x:auto;padding:8px 0 4px}
.thumbs button{flex:0 0 auto;border:2px solid transparent;padding:0;background:none;cursor:pointer;border-radius:3px}
.thumbs button[aria-current="true"]{border-color:var(--fg)}
.thumbs img{display:block;width:92px;height:69px;object-fit:cover;border-radius:2px;background:var(--soft)}
.cap{font-size:13px;color:var(--muted);margin-top:2px;min-height:1.4em}
.text p{margin:12px 0}.text ul,.text ol{padding-left:24px}.text li{margin:5px 0}
.text a{color:var(--fg)}
code{font-family:var(--mono);font-size:.88em;background:var(--chip);padding:1px 5px;border-radius:3px}
.files{display:grid;gap:8px;margin-top:16px}
.file{display:flex;align-items:center;gap:12px;border:1px solid var(--rule);border-radius:4px;padding:10px 12px;background:var(--soft);min-width:0}
.file .ic{flex:0 0 auto;width:34px;height:40px;border:1.5px solid var(--muted);border-radius:3px;display:grid;place-items:center;font-size:10px;font-weight:700;color:var(--muted)}
.file .nm{flex:1;min-width:0;font-size:14px;word-break:break-all}
.file .dl{font-size:13px;font-weight:600;white-space:nowrap}
.supplies{border-top:3px solid var(--fg);padding-top:12px}
.video{aspect-ratio:16/9;width:100%;border:1px dashed var(--muted);border-radius:4px;display:grid;place-items:center;color:var(--muted);font-size:14px;margin:16px 0;text-align:center;padding:12px}
"""

JS = """
document.querySelectorAll('.gal').forEach(g=>{
  const main=g.querySelector('.main'), cap=g.querySelector('.cap');
  g.querySelectorAll('.thumbs button').forEach(b=>b.addEventListener('click',()=>{
    main.src=b.dataset.src; main.alt=b.dataset.cap; cap.textContent=b.dataset.cap;
    g.querySelectorAll('.thumbs button').forEach(x=>x.setAttribute('aria-current','false')); b.setAttribute('aria-current','true');
  }));
});
"""


def gallery(images):
    if not images:
        return ""
    f0, c0 = images[0]
    thumbs = ""
    if len(images) > 1:
        thumbs = '<div class="thumbs">' + "".join(
            '<button type="button" aria-current="%s" data-src="source/images/%s" data-cap="%s" aria-label="Show image %d"><img src="source/images/%s" alt="" loading="lazy"></button>'
            % ("true" if k == 0 else "false", html.escape(f), html.escape(c), k + 1, html.escape(f)) for k, (f, c) in enumerate(images)) + "</div>"
    return ('<div class="gal"><img class="main" src="source/images/%s" alt="%s" loading="lazy">%s<div class="cap">%s</div></div>'
            % (html.escape(f0), html.escape(c0), thumbs, html.escape(c0)))


def files(names):
    if not names:
        return ""
    out = '<div class="files">'
    for n in names:
        ext = n.rsplit(".", 1)[-1].upper()
        size = (ATT / n).stat().st_size
        sz = "%.1f MB" % (size / 1e6) if size > 1e6 else "%d kB" % (size // 1000)
        out += '<div class="file"><span class="ic">%s</span><span class="nm">%s <span style="color:var(--muted)">· %s</span></span><span class="dl">Download</span></div>' % (ext, html.escape(n), sz)
    return out + "</div>"


secs, toc = [], []
for i, (label, s) in enumerate(steps):
    sid = "p%02d" % i
    if i == 0:
        imgs = s["images"][1:]          # the cover is shown above
        body = nbsp(s["body"].strip())
        secs.append('<section id="%s">%s<a class="video" href="https://youtu.be/mf9TDWCvyz4" target="_blank" rel="noopener">Demo video on YouTube (it plays here on Instructables): youtu.be/mf9TDWCvyz4</a><div class="text">%s</div></section>'
                    % (sid, gallery(imgs), body))
        continue
    toc.append('<li><a href="#%s">%s</a></li>' % (sid, html.escape(label)))
    cls = ' class="supplies"' if label == "Supplies" else ""
    secs.append('<section id="%s"%s><h2>%s</h2>%s<div class="text">%s</div>%s</section>'
                % (sid, cls, html.escape(label), gallery(s["images"]), nbsp(s["body"].strip()), files(s["attach"])))

cover = C.INTRO["images"][0][0]
page = """<title>Wind Tunnel Layout Preview</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="artifact-thumbnail" href="source/images/thumb.jpg">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700&display=swap">
<style>%s</style>
<div class="note">Layout preview: roughly how the published Instructable will read. Instructables' own page styling will differ.</div>
<main class="page">
<h1>%s</h1>
<div class="by"><span>By <b>notnamansinha</b></span><span>in %s</span><span>Published draft · November 2026</span></div>
<img class="cover" src="source/images/%s" alt="Cover photo of the wind tunnel">
<details class="toc" open><summary>Contents: Supplies and %d steps</summary><ul>%s</ul></details>
%s
</main>
<script>%s</script>
""" % (CSS, html.escape(C.TITLE), html.escape(C.CATEGORY), html.escape(cover), len(C.STEPS), "".join(toc), "".join(secs), JS)
OUT.write_text(page, encoding="utf-8")
print(OUT, len(page) // 1024, "kB")
