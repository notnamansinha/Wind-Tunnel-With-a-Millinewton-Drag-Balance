"""Build everything the team needs to put the Instructable online, from content.py.

Outputs in 12_Instructables/:
  Instructable_Wind_Tunnel.html  review page; every step has a Copy button that copies its text with formatting
  Instructable_Text.md           the same text as Markdown (archive / plain paste)
  PHOTO_SHOT_LIST.md             photos still to take and facts to confirm, per step
  upload_by_step/Step_NN_.../    the step's images numbered in order + ATTACH_THESE.txt
Run:  python build_page.py
"""
import html
import re
import shutil
from pathlib import Path

import content as C

HERE = Path(__file__).resolve().parent
OUTDIR = HERE.parent
IMG = HERE / "images"
ATT = OUTDIR / "attachments"
UNITS = r"(mm²|mm|m/s|m³/s|m²|kg/m³|Pa|hPa|mN|µN|N|kg|g|°C|%|V|mV|nV|A|mA|µF|nF|kΩ|Ω|µs|ns|ms|s|min|rpm|Hz|kHz|MB|kB|cfm|W|K|counts|mg|m)"
NB = " "

steps = [("Intro", C.INTRO), ("Supplies", C.SUPPLIES)] + [("Step %d: %s" % (i + 1, s["title"]), s) for i, s in enumerate(C.STEPS)]

# ---------------------------------------------------------------- checks
missing = []
for label, s in steps:
    for f, _ in s["images"]:
        if not (IMG / f).exists():
            missing.append((label, f))
    for a in s["attach"]:
        if not (ATT / a).exists():
            missing.append((label, a))
if missing:
    raise SystemExit("missing files: %s" % missing)


def nbsp(text):
    # non-breaking space between a number and its unit, outside <code>
    parts = re.split(r"(<code>.*?</code>)", text, flags=re.S)
    out = []
    for p in parts:
        if not p.startswith("<code>"):
            p = re.sub(r"(\d) (?=%s\b|%s(?=[\s,.;:)]))" % (UNITS, UNITS), r"\1" + NB, p)
        out.append(p)
    return "".join(out)


def slug(i, label):
    return "s%02d" % i


# ---------------------------------------------------------------- HTML page
CSS = """
:root{--bg:#ffffff;--fg:#111111;--muted:#5b5b5b;--rule:#d6d6d6;--soft:#f4f4f4;--code:#f0f0f0;
--sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Arial,sans-serif;--serif:"Source Serif 4",Georgia,"Times New Roman",serif;
--mono:"IBM Plex Mono",ui-monospace,Consolas,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#121212;--fg:#ececec;--muted:#a3a3a3;--rule:#3a3a3a;--soft:#1c1c1c;--code:#232323;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#121212;--fg:#ececec;--muted:#a3a3a3;--rule:#3a3a3a;--soft:#1c1c1c;--code:#232323;color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--fg);font-family:var(--serif);font-size:17px;line-height:1.6;margin:0}
.wrap{max-width:1180px;margin:0 auto;padding-block:32px 80px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));
display:grid;grid-template-columns:250px minmax(0,1fr);gap:48px}
nav{position:sticky;top:calc(env(safe-area-inset-top,0px) + 16px);align-self:start;max-height:calc(100vh - 32px);overflow:auto;font-family:var(--sans);font-size:13px;line-height:1.35}
nav a{display:block;color:var(--muted);text-decoration:none;padding:3px 0}
nav a:hover,nav a:focus-visible{color:var(--fg);text-decoration:underline}
nav .navhead{font-weight:600;color:var(--fg);margin:0 0 8px;text-transform:uppercase;letter-spacing:.06em;font-size:11.5px}
main{min-width:0}
header.top{border-bottom:2px solid var(--fg);padding-bottom:18px;margin-bottom:8px}
.kicker{font-family:var(--sans);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:0 0 6px}
h1{font-family:var(--sans);font-weight:700;font-size:clamp(26px,3.6vw,38px);line-height:1.15;margin:0 0 12px;text-wrap:balance}
.meta{font-family:var(--sans);font-size:13.5px;color:var(--muted);display:grid;gap:4px}
.meta b{color:var(--fg);font-weight:600}
.howto{font-family:var(--sans);font-size:14px;border:1px solid var(--rule);padding:14px 16px;margin:18px 0 8px;background:var(--soft)}
.howto ol{margin:6px 0 0 18px;padding:0}
section.step{border-top:1px solid var(--rule);padding-top:26px;margin-top:34px}
.sh{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}
h2{font-family:var(--sans);font-size:23px;line-height:1.25;margin:0;text-wrap:balance}
button.copy{font-family:var(--sans);font-size:13px;border:1px solid var(--fg);background:var(--bg);color:var(--fg);padding:5px 12px;cursor:pointer}
button.copy:hover{background:var(--fg);color:var(--bg)}
button.copy:focus-visible{outline:2px solid var(--fg);outline-offset:2px}
.body{max-width:72ch}
.body p{margin:12px 0}
.body ul,.body ol{padding-left:24px}
.body li{margin:5px 0}
.body a{color:var(--fg)}
code{font-family:var(--mono);font-size:.86em;background:var(--code);padding:1px 5px}
.figs{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px;margin:20px 0 6px}
figure{margin:0;min-width:0}
figure img{display:block;width:100%;height:auto;border:1px solid var(--rule);background:#fff}
figcaption{font-family:var(--sans);font-size:12.5px;line-height:1.4;color:var(--muted);margin-top:6px}
figcaption .fn{font-family:var(--mono);font-size:11px;display:block;margin-top:2px;word-break:break-all}
.files{font-family:var(--sans);font-size:13.5px;margin:14px 0 0}
.files span{font-family:var(--mono);font-size:12.5px;border:1px solid var(--rule);padding:1px 6px;margin:3px 4px 0 0;display:inline-block}
.notes{font-family:var(--sans);font-size:13.5px;border:1px dashed var(--muted);padding:12px 14px;margin:16px 0 0;max-width:72ch}
.notes h3{font-size:11.5px;letter-spacing:.07em;text-transform:uppercase;margin:0 0 6px;color:var(--muted);font-weight:600}
.notes ul{margin:4px 0 8px 18px;padding:0}
.toast{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(env(safe-area-inset-bottom,0px) + 20px);font-family:var(--sans);font-size:14px;
background:var(--fg);color:var(--bg);padding:8px 14px;opacity:0;transition:opacity .2s;pointer-events:none}
.toast.on{opacity:1}
@media (max-width:900px){.wrap{grid-template-columns:1fr;gap:16px}nav{position:static;max-height:none;border:1px solid var(--rule);padding:12px}
nav .list{columns:2;column-gap:16px}}
@media (prefers-reduced-motion:reduce){.toast{transition:none}}
"""

JS = """
const toast=document.getElementById('toast');
function show(m){toast.textContent=m;toast.classList.add('on');setTimeout(()=>toast.classList.remove('on'),1600);}
document.querySelectorAll('button.copy').forEach(b=>b.addEventListener('click',async()=>{
  const el=document.getElementById(b.dataset.target);
  const htmlText=el.innerHTML, plain=el.innerText;
  try{ if(window.ClipboardItem){ await navigator.clipboard.write([new ClipboardItem({'text/html':new Blob([htmlText],{type:'text/html'}),'text/plain':new Blob([plain],{type:'text/plain'})})]); show('Copied with formatting'); return; } throw 0; }
  catch(e){ try{ await navigator.clipboard.writeText(plain); show('Copied as plain text'); return; }catch(e2){} }
  const r=document.createRange(); r.selectNodeContents(el); const s=getSelection(); s.removeAllRanges(); s.addRange(r); show('Selected: press Ctrl+C');
}));
"""


def figure(f, cap):
    return ('<figure><img src="source/images/%s" alt="%s" loading="lazy"><figcaption>%s<span class="fn">%s</span></figcaption></figure>'
            % (html.escape(f), html.escape(cap), html.escape(cap), html.escape(f)))


nav, secs = [], []
for i, (label, s) in enumerate(steps):
    sid = slug(i, label)
    nav.append('<a href="#%s">%s</a>' % (sid, html.escape(label)))
    figs = "".join(figure(f, c) for f, c in s["images"])
    files = ("<p class=\"files\"><b>Attach to this step:</b> " + "".join("<span>%s</span>" % html.escape(a) for a in s["attach"]) + "</p>") if s["attach"] else ""
    notes = ""
    if s["photos"] or s["confirm"]:
        notes = '<div class="notes"><h3>Notes for the team (not part of the Instructable)</h3>'
        if s["photos"]:
            notes += "<b>Photos to take</b><ul>" + "".join("<li>%s</li>" % html.escape(p) for p in s["photos"]) + "</ul>"
        if s["confirm"]:
            notes += "<b>Please confirm</b><ul>" + "".join("<li>%s</li>" % html.escape(p) for p in s["confirm"]) + "</ul>"
        notes += "</div>"
    secs.append('<section class="step" id="%s"><div class="sh"><h2>%s</h2><button class="copy" data-target="b%s">Copy text</button></div>'
                '<div class="body" id="b%s">%s</div>%s%s%s</section>'
                % (sid, html.escape(label), sid, sid, nbsp(s["body"].strip()), ('<div class="figs">%s</div>' % figs) if figs else "", files, notes))

page = """<title>Wind Tunnel Instructable</title>
<link rel="artifact-thumbnail" href="source/images/thumb.jpg">
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400&family=IBM+Plex+Sans:wght@400;600;700&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap">
<style>%s</style>
<div class="wrap">
<nav aria-label="Steps"><p class="navhead">Steps</p><div class="list">%s</div></nav>
<main>
<header class="top">
<p class="kicker">Instructables draft · ENR206, Ahmedabad University · November 2026</p>
<h1>%s</h1>
<div class="meta">
<div><b>Other title options:</b> %s</div>
<div><b>Category:</b> %s</div>
<div><b>Tags:</b> %s</div>
<div><b>Length:</b> intro, supplies and %d steps · %d images · %d attachments</div>
</div>
<div class="howto"><b>How to use this page.</b>
<ol>
<li>In the Instructables editor, create a step with the same title.</li>
<li>Press <i>Copy text</i> and paste into the step's text box (bold, italics, lists and links come across).</li>
<li>Upload that step's images from <span style="font-family:var(--mono)">upload_by_step/</span> in the order shown, and attach the listed files from <span style="font-family:var(--mono)">attachments/</span>.</li>
<li>The dashed boxes are notes for the team and are not pasted.</li>
</ol></div>
</header>
%s
</main></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script>%s</script>
""" % (CSS, "".join(nav), html.escape(C.TITLE), html.escape(" | ".join(C.ALT_TITLES)), html.escape(C.CATEGORY), html.escape(C.TAGS),
       len(C.STEPS), sum(len(s["images"]) for _, s in steps), len({a for _, s in steps for a in s["attach"]}), "".join(secs), JS)
(OUTDIR / "Instructable_Wind_Tunnel.html").write_text(page, encoding="utf-8")


# ---------------------------------------------------------------- Markdown copy
def to_md(h):
    h = h.strip()
    h = re.sub(r"<a href=\"([^\"]+)\">(.*?)</a>", r"[\2](\1)", h)
    h = re.sub(r"</?b>", "**", h)
    h = re.sub(r"</?i>", "*", h)
    h = re.sub(r"<code>(.*?)</code>", r"`\1`", h)
    h = re.sub(r"<sub>(.*?)</sub>", r"_\1", h)
    h = re.sub(r"<sup>(.*?)</sup>", r"^\1", h)
    h = re.sub(r"<br>\s*", "  \n", h)

    def ol(m):
        items = re.findall(r"<li>(.*?)</li>", m.group(1), flags=re.S)
        return "\n" + "\n".join("%d. %s" % (k + 1, " ".join(x.split())) for k, x in enumerate(items)) + "\n"

    def ul(m):
        items = re.findall(r"<li>(.*?)</li>", m.group(1), flags=re.S)
        return "\n" + "\n".join("- %s" % " ".join(x.split()) for x in items) + "\n"
    h = re.sub(r"<ol>(.*?)</ol>", ol, h, flags=re.S)
    h = re.sub(r"<ul>(.*?)</ul>", ul, h, flags=re.S)
    h = re.sub(r"<p>(.*?)</p>", lambda m: "\n" + " ".join(m.group(1).split()) + "\n", h, flags=re.S)
    return html.unescape(re.sub(r"\n{3,}", "\n\n", h)).strip()


md = ["# " + C.TITLE, "", "Alternative titles: " + " | ".join(C.ALT_TITLES), "Category: " + C.CATEGORY, "Tags: " + C.TAGS, ""]
for label, s in steps:
    md += ["", "## " + label, "", to_md(s["body"]), ""]
    if s["images"]:
        md.append("Images: " + ", ".join(f for f, _ in s["images"]))
    if s["attach"]:
        md.append("Attach: " + ", ".join(s["attach"]))
(OUTDIR / "Instructable_Text.md").write_text("\n".join(md) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- photo shot list
sl = ["# Photos to take and facts to confirm", "",
      "Your photos of 26 Nov 2026 are now placed in Intro, Steps 1, 10, 14, 16, 17, 18, 19, 20, 21, 22, 23, 28 and 31 "
      "(edited copies in source/images/ph_*.jpg, metadata removed). The demo video is video/demo_video_1280x720.mp4: "
      "upload it to YouTube and embed it in the intro. What is still open:", ""]
for label, s in steps:
    if s["photos"] or s["confirm"]:
        sl += ["## " + label]
        sl += ["- [ ] PHOTO: " + p for p in s["photos"]]
        sl += ["- [ ] CONFIRM: " + p for p in s["confirm"]]
        sl.append("")
(OUTDIR / "PHOTO_SHOT_LIST.md").write_text("\n".join(sl), encoding="utf-8")

# ---------------------------------------------------------------- upload folders
up = OUTDIR / "upload_by_step"
if up.exists():
    shutil.rmtree(up)
for i, (label, s) in enumerate(steps):
    title = label.split(": ", 1)[-1]
    name = re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_")[:48]
    d = up / (("Step_00a_%s" % name) if i == 0 else ("Step_00b_%s" % name) if i == 1 else ("Step_%02d_%s" % (i - 1, name)))
    d.mkdir(parents=True)
    for k, (f, cap) in enumerate(s["images"]):
        shutil.copyfile(IMG / f, d / ("%02d_%s" % (k + 1, f)))
    txt = ["Step: " + label, ""]
    txt += ["Images, in this order:"] + ["  %02d  %s" % (k + 1, cap) for k, (f, cap) in enumerate(s["images"])]
    if s["attach"]:
        txt += ["", "Attach these files from ../../attachments/:"] + ["  " + a for a in s["attach"]]
    (d / "ATTACH_THESE.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")

n_img = sum(len(s["images"]) for _, s in steps)
words = sum(len(re.sub(r"<[^>]+>", " ", s["body"]).split()) for _, s in steps)
print("steps:", len(C.STEPS), "| images:", n_img, "| words:", words)
