#!/usr/bin/env python3
"""Also looks up each homework's solutions (Homework Solutions/<course>/<unit>/<name>_Solutions.docx on Drive).
Reads the Homework question PDFs in Google Drive (My Drive/Courses/Resources/Homework/<course>/<unit>/) from the local
Drive mount, takes each file's Drive id, and writes homework_links.json: per course, the units (in course order) with their
homework links. build.py puts these at the top of each Course Details (timeline) page.
Items are ordered as they first appear in the timeline's weeks, then alphabetically. Run after adding a homework to Drive."""
import os, re, json, glob, subprocess
P = "/Users/luke/Library/CloudStorage/OneDrive-GlowScotland/Resources/Physics"
RES = glob.glob(os.path.expanduser("~/Library/CloudStorage/GoogleDrive-*/My Drive/Courses/Resources"))[0]
HW = os.path.join(RES, "Homework")
HWS = os.path.join(RES, "Homework Solutions")
here = os.path.dirname(os.path.abspath(__file__))
COURSES = {  # key: (Drive folder, timeline file, [(Drive unit folder, heading)] in course order)
 "higher": ("Higher Physics", "Higher/Course hub/Parent and pupil guide - Higher Physics.html",
            [("ODU","Our Dynamic Universe"),("Particles","Particles"),("Waves","Waves"),("Electricity","Electricity")]),
 "s3": ("S3 Physics", "S3/Course hub/Parent and pupil guide - S3 Physics.html", [("Dynamics","Dynamics"),("Waves","Waves")]),
 "n5": ("N5 Physics", "N5/Course hub/Parent and pupil guide - National 5 Physics.html",
        [("Dynamics","Dynamics"),("PoM","Properties of Matter"),("Electricity","Electricity"),("Waves","Waves"),("Radiation","Radiation"),("Space","Space")]),
}
try: KNOWN = json.load(open(os.path.join(P,".pipeline-tools","solutions_links.json"),encoding="utf-8")).get("homework",{})   # fallback if Drive has no id on disk
except Exception: KNOWN = {}
def known_id(folder, unit, name):
    m = re.search(r"/d/([^/]+)", KNOWN.get(f"{folder}/{unit}/{name}", "")); return m.group(1) if m else ""
def drive_id(p):
    r = subprocess.run(["xattr","-p","com.google.drivefs.item-id#S",p],capture_output=True,text=True)
    return r.stdout.strip()
def title(stem):
    t = re.sub(r"^(Hphys|N5phys|S3phys)_","",stem); t = re.sub(r"_Homework$","",t)
    t = t.replace("_"," ").replace("Newtons Law of","Newton’s Law of").replace("Ohms Law","Ohm’s Law")
    if stem.startswith("S3phys_"): t = (t[0] + t[1:].lower()).replace("speed time","speed-time")   # S3 file names are Title Case
    return t
out = {}
for key,(folder,tl,units) in COURSES.items():
    weeks = []
    if tl:   # courses with a timeline: use its order and its pupil-friendly names
        s = open(os.path.join(P,tl),encoding="utf-8").read(); i = s.index("const WEEKS = ")+14
        weeks,_ = json.JSONDecoder().raw_decode(s[i:])
    order, names = [], {}
    for w in weeks:
        for t,u in (w.get("hwlinks") or []):
            m = re.search(r"/d/([^/]+)",u)
            if m and m.group(1) not in order: order.append(m.group(1)); names[m.group(1)] = t   # use the timeline's own wording
    res = []
    for ud,head in units:
        d = os.path.join(HW,folder,ud)
        if not os.path.isdir(d): continue
        items = []
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith(".pdf"): continue
            fid = drive_id(os.path.join(d,f))
            if not fid: continue
            sp = os.path.join(HWS, folder, ud, re.sub(r"\.pdf$", "", f) + "_Solutions.docx")   # N5phys_X_Homework.pdf -> N5phys_X_Homework_Solutions.docx
            sid = (drive_id(sp) if os.path.exists(sp) else "") or known_id(folder, ud, os.path.basename(sp))
            items.append({"title":names.get(fid) or title(f[:-4]),"url":f"https://drive.google.com/file/d/{fid}/view","id":fid,
                          "solutions":f"https://drive.google.com/file/d/{sid}/view" if sid else None})
        items.sort(key=lambda x:(order.index(x["id"]) if x["id"] in order else 999, x["title"]))
        if items: res.append({"unit":head,"items":[{"title":x["title"],"url":x["url"],"solutions":x["solutions"]} for x in items]})
    out[key] = res
    print(key,[(u["unit"],len(u["items"])) for u in res])
    for u in res:
        for x in u["items"]:
            if not x["solutions"]: print("   no solutions found for:",u["unit"],"-",x["title"])
json.dump(out,open(os.path.join(here,"homework_links.json"),"w",encoding="utf-8"),indent=1,ensure_ascii=False)
