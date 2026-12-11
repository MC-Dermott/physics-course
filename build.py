#!/usr/bin/env python3
"""Builds the physics course guide (same idea as mymathscourse.github.io).
Edit LINKS / LEVELS, run `python3 build.py`, publish this folder (e.g. GitHub Pages).
Course Details pages (timeline.html) are the pupil/parent guides copied from each level's Course hub."""
import os, shutil, html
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

LEVELS = [  # key, title, blurb, group, kwantum hash, trainer course, guide file (or None)
 ("s3","S3 Physics","Dynamics, waves and electricity","BGE","science",None,None),
 ("n5","National 5 Physics","Dynamics, electricity, properties of matter, waves, radiation and space","Senior phase","physics-n5","n5","N5/Course hub/Parent and pupil guide - National 5 Physics.html"),
 ("higher","Higher Physics","Our dynamic universe, particles and waves, electricity","Senior phase","physics-higher","higher","Higher/Course hub/Parent and pupil guide - Higher Physics.html"),
 ("ah","Advanced Higher Physics","Rotational motion and astrophysics, quanta and waves","Senior phase","physics-ah","ah",None),
]
KW = "https://kwantum.uk/#"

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

# home
groups = {}
for k,t,b,g,*_ in LEVELS: groups.setdefault(g, []).append(card(f"{k}/index.html", t, b))
body = '<h1>Physics course guide</h1><p class="lead">Choose your course to learn, practise and see what is coming up.</p>'
for g, items in groups.items(): body += f'<h2>{g}</h2><ul class="list">{"".join(items)}</ul>'
write("index.html", page("Physics course guide", body, "", ""))

for k,t,b,g,kw,course,guide in LEVELS:
    crumb = f'<span>/</span><span>{t}</span>'
    learn = card(KW+kw, "Learn", "Lessons, notes and simulations on Kwantum", "📖", True)
    practice = card("practice.html", "Practise", "Choose the app or a type of written question to practise", "✏️")
    if guide:
        shutil.copy(os.path.join(P, guide), os.path.join(here, k, "timeline.html")) if os.path.isdir(os.path.join(here,k)) else (os.makedirs(os.path.join(here,k)), shutil.copy(os.path.join(P, guide), os.path.join(here, k, "timeline.html")))
        tl = card("timeline.html", "Course Details", "What we are learning each week, tests and key dates", "🗓️")
    else:
        tl = soon("Course Details", "Coming soon", "🗓️")
    body = f'<div class="eyebrow">{g} · 2026–27</div><h1>{t}</h1><p class="lead">{b}</p><ul class="list grid3">{learn}{practice}{tl}</ul>'
    write(f"{k}/index.html", page(t, body, "../", crumb))
    items = card(APP_URL, "Practice app", "Scaffolded questions, exam-style questions and past papers", "🧪", True)
    for folder, src, ttl, blurb, icon in TRAINERS:
        if course: items += card(f"../{folder}/index.html?course={course}", ttl, blurb, icon)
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
    return h.replace("</body>", fix + "</body>")

for folder, src, *_ in TRAINERS:
    os.makedirs(os.path.join(here, folder), exist_ok=True)
    h = open(os.path.join(P, "Higher/Explain trainer", src), encoding="utf-8").read()
    open(os.path.join(here, folder, "index.html"), "w", encoding="utf-8").write(localise(h))
print("built")
