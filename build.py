#!/usr/bin/env python3
"""Builds the physics course guide (same idea as mymathscourse.github.io).
Edit LINKS / LEVELS, run `python3 build.py`, publish this folder (e.g. GitHub Pages).
Course Details pages (timeline.html) are the pupil/parent guides copied from each level's Course hub."""
import json, os, shutil, html
here = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(here)

APP_URL = "https://qsphysics.streamlit.app"          # N5physics app (Streamlit)
TRAINER = "explain/index.html"                     # copy of Higher/Explain trainer/explain.html (takes ?course=)
# Each trainer page is copied from Higher/Explain trainer/<src> to <folder>/index.html (all take ?course=)
TRAINERS = [  # folder, source file, card title, card blurb, icon
 ("explain","explain.html","Explain questions","Explain and justify questions, with marking points to tick off","💬"),
 ("openended","openended.html","Open-ended questions","3-mark ‘comment’ questions: plan, write, then judge your own answer","📝"),
 ("flashcards","flashcards.html","Key principle flashcards","Learn the key ideas and terms that answers are built from","🗂️"),
]
SITE = "https://mc-dermott.github.io/explain-trainer/"
ASSIGN_URL = "https://mc-dermott.github.io/assignment-helper/"   # N5 and Higher assignment practice (source: ~/Documents/Projects/Physics/assignment-helper)

LEVELS = [  # key, title, blurb, group, kwantum hash, trainer course, guide file (or None)
 ("s3","S3 Physics","Dynamics, waves and electricity","BGE","science",None,"S3/Course hub/Parent and pupil guide - S3 Physics.html"),
 ("n5","National 5 Physics","Dynamics, electricity, properties of matter, waves, radiation and space","Senior phase","physics-n5","n5","N5/Course hub/Parent and pupil guide - National 5 Physics.html"),
 ("higher","Higher Physics","Our dynamic universe, particles and waves, electricity","Senior phase","physics-higher","higher","Higher/Course hub/Parent and pupil guide - Higher Physics.html"),
 ("ah","Advanced Higher Physics","Rotational motion and astrophysics, quanta and waves","Senior phase","physics-ah","ah",None),
]
KW = "https://kwantum.uk/#"
# S3 has its own revision site in place of Kwantum (source: ~/Documents/Projects/Physics/s3-physics-site)
S3_SITE = "https://mc-dermott.github.io/s3-physics-revision/"

CSS = """:root{--teal:#1C6670;--deep:#0E3A42;--sand:#F3C64F;--bg:#F3F6F5;--ink:#14282C;--muted:#4C6367;--line:#D5E0DE}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.5 "Atkinson Hyperlegible",system-ui,sans-serif}
h1,h2,h3{font-family:Lexend,system-ui,sans-serif;line-height:1.25;margin:0}a{color:var(--teal)}
:focus-visible{outline:3px solid var(--sand);outline-offset:2px}
header{background:#fff;border-bottom:1px solid var(--line);padding:12px 16px}
header .in{display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-weight:700}
header a{text-decoration:none;color:var(--deep)}header span{color:var(--muted);font-weight:400}
.in{max-width:900px;margin:0 auto}main{max-width:900px;margin:0 auto;padding:28px 16px 60px}
.eyebrow{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-weight:700}
h1{font-size:34px;margin:6px 0 8px}.lead{color:var(--muted);margin:0 0 22px}
h2{font-size:20px;margin:30px 0 10px}
.list{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.list a,.soon{display:block;background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 18px;text-decoration:none;color:var(--ink)}
.list a:hover{border-color:var(--teal);box-shadow:0 2px 10px rgba(14,58,66,.12)}
.list b{font:700 20px Lexend,sans-serif;display:block;color:var(--deep)}.list small{color:var(--muted);font-size:16px}
.grid3{grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
.soon{opacity:.55;border-style:dashed}
.ico{font-size:28px;display:block;margin-bottom:4px}
.back{display:inline-block;margin-bottom:10px}"""

def page(title, body, root, crumbs=""):
    return f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Lexend:wght@500;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<header><div class="in"><a href="{root}index.html">Physics course guide</a>{crumbs}</div></header>
<main>{body}</main></body></html>"""

def card(href, title, sub, ico="", ext=False):
    t = ' target="_blank" rel="noopener"' if ext else ""
    return f'<li><a href="{href}"{t}><span class="ico">{ico}</span><b>{title}</b><small>{sub}</small></a></li>'
def soon(title, sub, ico=""):
    return f'<li><div class="soon"><span class="ico">{ico}</span><b>{title}</b><small>{sub}</small></div></li>'

def write(rel, s):
    p = os.path.join(here, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(s)

HWL = json.load(open(os.path.join(here, "homework_links.json"), encoding="utf-8")) if os.path.exists(os.path.join(here, "homework_links.json")) else {}
HW_BTN_CSS = (".hwbtn{display:flex;gap:12px;align-items:center;background:var(--deep);color:#fff;text-decoration:none;border-radius:12px;"
              "padding:14px 18px;margin:14px 0;border:2px solid var(--deep)}.hwbtn:hover{background:var(--teal);border-color:var(--teal)}"
              ".hwbtn .ic{font-size:26px}.hwbtn b{font:700 19px Lexend,sans-serif;display:block}.hwbtn small{color:#CFE0E2;font-size:15px}"
              ".hwbtn .go{margin-left:auto;font-size:24px}")
def add_homework_button(h, key):
    """A button at the top of a timeline page that opens the separate Homework page (homework.html) for that course."""
    if not HWL.get(key): return h
    assert "<main>" in h and "</style>" in h
    btn = ('<a class="hwbtn" href="homework.html"><span class="ic" aria-hidden="true">📝</span>'
           '<span><b>Homework</b><small>Question sheets and solutions, by unit</small></span><span class="go" aria-hidden="true">→</span></a>\n')
    h = h.replace("</style>", HW_BTN_CSS + "</style>", 1)
    return h.replace("<main>", "<main>\n" + btn, 1)


OUTCOMES = json.load(open(os.path.join(here, "outcomes_data.json"), encoding="utf-8")) if os.path.exists(os.path.join(here, "outcomes_data.json")) else {}
OUT_CSS = (".lo{margin:6px 0 2px}.lo>summary{cursor:pointer;font-weight:700;color:var(--teal,#1C6670)}.lo h4{margin:14px 0 4px;font-size:1em}"
           ".lo ul{margin:4px 0 8px;padding-left:1.1em}.lo li{margin:6px 0}.lo .lk{font-size:.86em;color:#4C6367;margin-top:2px;line-height:1.7}"
           ".lo .lk b{font-weight:700}.lo .lk a{margin-right:.55em;white-space:nowrap}.lo .gpp{font-size:.86em;color:#4C6367;line-height:1.7;margin:2px 0 6px}"
           ".lo .gpp a{margin-right:.55em;white-space:nowrap}.lo .nt{font-style:italic;font-size:.9em;color:#4C6367}")
OUT_JS = r"""
const OUTCOMES = __DATA__;
const olinks = (arr) => arr.map(s => s[1] ? `<a href="${esc(s[1])}" target="_blank" rel="noopener">${esc(s[0])}</a>` : `<span>${esc(s[0])}</span>`).join(" ");
function loHTML(w, lk) {
  const docs = (w.lo || []), oc = OUTCOMES[w.date];
  if (!docs.length && !oc) return "";
  let h = `<div class="row"><span class="lab">What is assessed</span> ${docs.length ? lk(docs) : (oc ? esc(oc.title) + ": the learning outcomes are listed below." : "")}`;
  if (oc) {
    const n = oc.groups.reduce((a, g) => a + g.rows.length, 0);
    h += `<details class="lo"><summary>Learning outcomes (${n}), with practice questions and past paper questions</summary>`;
    oc.groups.forEach(g => {
      h += `<h4>${esc(g.name)}</h4>`;
      if (g.note) h += `<p class="nt">${esc(g.note)}</p>`;
      if ((g.pp || []).length) h += `<p class="gpp"><b>Past paper questions on this topic:</b> ${olinks(g.pp)}</p>`;
      if ((g.app || []).length) h += `<p class="gpp"><b>Practise in the app:</b> ${olinks(g.app)}</p>`;
      h += "<ul>" + g.rows.map(r => `<li>${esc(r.t)}${(r.pp.length || r.app.length) ? `<div class="lk">${r.pp.length ? `<b>Past papers:</b> ${olinks(r.pp)} ` : ""}${r.app.length ? `${r.pp.length ? "<br>" : ""}<b>Practise:</b> ${olinks(r.app)}` : ""}</div>` : ""}</li>`).join("") + "</ul>";
    });
    h += "</details>";
  }
  return h + "</div>";
}
"""
def add_outcomes(h, key):
    """Learning outcomes (with app practice and past paper question links) in the assessment weeks of a course details page."""
    data = OUTCOMES.get(key)
    if not data: return h
    old = 'const lo = (w.lo || []).length ? `<div class="row"><span class="lab">What is assessed</span> ${lk(w.lo)}</div>` : "";'
    assert old in h and "// ===== display code =====" in h and "</style>" in h
    h = h.replace(old, "const lo = loHTML(w, lk);", 1)
    h = h.replace("// ===== display code =====", OUT_JS.replace("__DATA__", json.dumps({d: a for d, a in data.items()}, ensure_ascii=False)) + "// ===== display code =====", 1)
    return h.replace("</style>", OUT_CSS + "</style>", 1)

HW_PAGE_CSS = (".hwrow{display:flex;gap:10px 16px;flex-wrap:wrap;align-items:center;justify-content:space-between;background:#fff;border:1px solid var(--line);"
               "border-radius:12px;padding:10px 16px;margin:8px 0}.hwrow b{font:700 17px Lexend,sans-serif;color:var(--deep)}"
               ".hwrow .acts{display:flex;gap:8px;flex-wrap:wrap}.hwrow a,.hwrow .na{display:inline-block;border-radius:99px;padding:4px 14px;font-size:16px;font-weight:700;text-decoration:none}"
               ".hwrow a.q{background:var(--teal);color:#fff}.hwrow a.q:hover{background:var(--deep)}"
               ".hwrow a.s{background:#fff;color:var(--teal);border:2px solid var(--teal)}.hwrow a.s:hover{background:#E8F1F2}"
               ".hwrow .na{color:var(--muted);font-weight:400;border:1px dashed var(--line)}")
def homework_page(key, title, units, back=("timeline.html","Course Details")):
    esc = html.escape
    body = (f'<a class="back" href="{back[0]}">← {back[1]}</a><h1>Homework</h1>'
            f'<p class="lead">{esc(title)}: question sheets and solutions, by unit. Open the question sheet to do or print the homework, and check your work against the solutions afterwards. </p>')
    for u in units:
        body += f'<h2>{esc(u["unit"])}</h2>'
        for i in u["items"]:
            sol = (f'<a class="s" href="{esc(i["solutions"])}" target="_blank" rel="noopener">Solutions</a>' if i.get("solutions")
                   else '<span class="na">Solutions not available yet</span>')
            qs = (f'<a class="q" href="{esc(i["url"])}" target="_blank" rel="noopener">Question sheet</a>' if i.get("url")
                  else '<span class="na">Question sheet: ask your teacher</span>')
            body += f'<div class="hwrow"><b>{esc(i["title"])}</b><span class="acts">{qs}{sol}</span></div>'
    return page(f"Homework – {title}", body, "../", f'<span>/</span><a href="index.html">{esc(title)}</a><span>/</span><span>Homework</span>').replace("</style>", HW_PAGE_CSS + "</style>", 1)

# home
groups = {}
for k,t,b,g,*_ in LEVELS: groups.setdefault(g, []).append(card(f"{k}/index.html", t, b))
body = '<h1>Physics course guide</h1><p class="lead">Choose your course to learn, practise and see what is coming up.</p>'
for g, items in groups.items(): body += f'<h2>{g}</h2><ul class="list">{"".join(items)}</ul>'
write("index.html", page("Physics course guide", body, "", ""))

for k,t,b,g,kw,course,guide in LEVELS:
    crumb = f'<span>/</span><span>{t}</span>'
    learn = card(KW+kw, "Learn", "Lessons, notes and simulations on Kwantum", "📖", True)
    if k == "s3":
        learn = card(S3_SITE, "Learn", "Lessons, simulations, practice questions and tests", "📖", True)
    practice = card("practice.html", "Practise", "Choose the app or a type of written question to practise", "✏️")
    if guide:
        shutil.copy(os.path.join(P, guide), os.path.join(here, k, "timeline.html")) if os.path.isdir(os.path.join(here,k)) else (os.makedirs(os.path.join(here,k)), shutil.copy(os.path.join(P, guide), os.path.join(here, k, "timeline.html")))
        tp = os.path.join(here, k, "timeline.html")
        _t = open(tp, encoding="utf-8").read()
        open(tp, "w", encoding="utf-8").write(add_outcomes(add_homework_button(_t, k), k))
        tl = card("timeline.html", "Course Details", "What we are learning each week, tests and key dates", "🗓️")
    else:
        tl = soon("Course Details", "Coming soon", "🗓️")
    if HWL.get(k):
        write(f"{k}/homework.html", homework_page(k, t, HWL[k], ("timeline.html","Course Details") if guide else ("index.html", t)))
        hw = card("homework.html", "Homework", "Question sheets and solutions, by unit", "📝")
    else:
        hw = soon("Homework", "Coming soon", "📝")
    body = f'<div class="eyebrow">{g} · 2026–27</div><h1>{t}</h1><p class="lead">{b}</p><ul class="list grid3">{learn}{practice}{hw}{tl}</ul>'
    write(f"{k}/index.html", page(t, body, "../", crumb))
    items = card(APP_URL, "Practice app", "Scaffolded questions, exam-style questions and past papers", "🧪", True)
    if k in ("n5","higher"):
        items += card(ASSIGN_URL + "?course=" + k, "Assignment helper", "Practise each part of the assignment write-up, then try a full virtual assignment", "🔬", True)
    for folder, src, ttl, blurb, icon in TRAINERS:
        if k == "s3" and folder == "explain": items += card(S3_SITE + "explain.html", ttl, blurb, icon, True)
        elif course: items += card(f"../{folder}/index.html?course={course}", ttl, blurb, icon)
        else: items += soon(ttl, "Not available for this level yet", icon)
    body = f'<a class="back" href="index.html">← {t}</a><h1>Practise</h1><p class="lead">{t}</p><ul class="list grid3">{items}</ul>'
    write(f"{k}/practice.html", page(f"Practise – {t}", body, "../", crumb))

def localise(h):
    """Point a trainer copy's links at the other copies on this site, and 'All trainers' back to the course's Practise screen."""
    for folder, src, *_ in TRAINERS:
        h = h.replace(SITE + src, f"../{folder}/index.html")
    h = h.replace("'" + SITE + "index.html?course='+k", "'../'+k+'/practice.html'")      # JS-built link
    h = h.replace('"' + SITE + "index.html?course='+k+'\"", '"../\'+k+\'/practice.html"')  # link inside a JS template string
    h = h.replace(SITE + "index.html", "../index.html")                                  # static fallback
    h = h.replace("⌂ All trainers", "← Practise")
    # static header links have no course in them: send them to the practice page of the course last used
    fix = ("<script>(function(){var c=new URLSearchParams(location.search).get('course');try{c=c||localStorage.getItem('explainTrainer.course')}catch(e){}"
           "if(!/^(n5|higher|ah)$/.test(c||''))return;document.querySelectorAll('a[href=\"../index.html\"]').forEach(function(a){a.href='../'+c+'/practice.html'})})()</script>")
    return h.replace("</body>", fix + '<script src="../pen.js"></script>' + "</body>")   # write-on-the-page pen

for folder, src, *_ in TRAINERS:
    os.makedirs(os.path.join(here, folder), exist_ok=True)
    h = open(os.path.join(P, "Higher/Explain trainer", src), encoding="utf-8").read()
    open(os.path.join(here, folder, "index.html"), "w", encoding="utf-8").write(localise(h))
shutil.copy(os.path.join(os.path.expanduser("~/Documents/Projects/Physics/s3-physics-site/site"), "pen.js"), os.path.join(here, "pen.js"))   # shared with the S3 site
print("built")
