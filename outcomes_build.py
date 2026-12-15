#!/usr/bin/env python3
"""Builds outcomes_data.json: the learning outcomes assessed in each assessment week of the N5 and Higher course details pages,
each linked to practice questions in the Physics app (qsphysics.streamlit.app) and to past paper questions (stand-alone PDFs on Drive).
build.py reads outcomes_data.json and adds it to the course details pages. Re-run after changing a learning outcomes document.
Sources: the prelim / unit-assessment learning outcomes documents (links read from the documents), the 'New N5 Physics' outcomes
documents, the past paper extracts, the Higher course specification (Electricity), and the assignment helper sections."""
import json, os, re, sys
from urllib.parse import urlencode
import docx
from docx.oxml.ns import qn

here = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(here)
REG = json.load(open(os.path.join(here, "app_registry.json"), encoding="utf-8"))
APP = "https://qsphysics.streamlit.app/"
HELPER = "https://mc-dermott.github.io/assignment-helper/"
LEVEL = {"n5": "National 5", "higher": "Higher"}
PPL = {"n5": json.load(open(os.path.join(P, ".pipeline-tools/n5_pp_singles/question_links.json"))),
       "higher": json.load(open(os.path.join(P, ".pipeline-tools/h_pp_singles/question_links.json")))}
problems = []

def app_link(course, text):
    """'Topic: Style' -> (text, deep link into the app); None if it is not in the app registry."""
    lvl = LEVEL[course]; topic, _, style = text.partition(": ")
    for e in REG[lvl].get(topic, []):
        if style and e["styles"] is not None and style not in e["styles"]: continue
        q = {"level": lvl, "unit": e["unit"], "topic": topic}
        if style and e["styles"] is not None: q["style"] = style
        return (text, APP + "?" + urlencode(q))
    if text.startswith(("Exam Style", "Not yet in the app")): return (text, "")      # a note, not a link
    problems.append(f"{course}: no app question for {text!r}"); return None

def cell_links(cell):
    out = []
    for p in cell.paragraphs:
        for h in p._p.findall(qn("w:hyperlink")):
            rid = h.get(qn("r:id"))
            if rid: out.append((''.join(t.text or '' for t in h.iter(qn("w:t"))).replace("\xa0", " ").strip(), cell.part.rels[rid].target_ref))
    return out

def parse_lo_doc(course, path, keep=None):
    """Groups of outcomes from a learning outcomes docx (columns: I can, past papers, app practice, rating)."""
    d = docx.Document(path); groups = []; cur = None
    for t in d.tables:
        for r in t.rows:
            uniq = []
            for c in r.cells:
                if all(c._tc is not u._tc for u in uniq): uniq.append(c)
            texts = [c.text.strip() for c in uniq]
            if not texts[0] or texts[0].startswith("I can…"): continue
            if len(uniq) == 1 or len(set(texts)) == 1:
                name = re.sub(r" *\(continued\)", "", texts[0])
                if groups and groups[-1]["name"] == name: cur = groups[-1]
                else: cur = {"name": name, "rows": []}; groups.append(cur)
                continue
            if cur is None: continue
            row = {"t": texts[0].replace("\xa0", " "), "pp": [], "app": []}
            if len(uniq) > 1: row["pp"] = [list(x) for x in cell_links(uniq[1])]
            if len(uniq) > 2:
                links = {tx: u for tx, u in cell_links(uniq[2])}
                for line in uniq[2].text.split("\n"):
                    line = line.strip()
                    if not line or line.lower().startswith("practise") and ":" not in line: continue
                    a = ([line, links[line]] if line in links else app_link(course, line))
                    if a: row["app"].append(list(a))
            cur["rows"].append(row)
    if keep: groups = [g for g in groups if keep(g["name"])]
    return [g for g in groups if g["rows"]]

REFRE = re.compile(r"^(\d{4}|Specimen|Spec)\s+(?:Section|Paper|P|S)\s*(\d)\s+Q(\d+)((?:\([A-Za-z]+\))*)")
def parse_extract(course, path):
    """Past paper questions listed in a 'Past paper extracts' document, as (label, link)."""
    d = docx.Document(path); out = []; seen = set(); links = PPL[course]
    for t in d.tables:
        for r in t.rows:
            m = REFRE.match(r.cells[0].text.strip())
            if not m: continue
            y, p, q, part = m.groups()
            if y[0].isdigit(): cands = [f"{y}-{p}-{q}"]
            elif course == "n5": cands = [f"Spec-{p}-{q}"]
            else: cands = [f"Spec-{p}-{q}", f"QSSpec-{p}-{q}"]      # Higher has two specimen papers; the old one has the longer multiple-choice paper
            key = next((k for k in cands if k in links), cands[0])
            if key not in links:
                problems.append(f"{course}: no PDF for {r.cells[0].text.strip()!r} ({key})"); continue
            if key in seen: continue
            seen.add(key)
            out.append(["%s P%s Q%s" % ("Spec" if not y[0].isdigit() else y, p, q), links[key]])
    return out

def group_from_outcomes(course, name, rows, pp=None, app_extra=None):
    """rows: [(text, [app 'Topic: Style' strings])]"""
    g = {"name": name, "rows": [], "pp": pp or []}
    for t, apps in rows:
        g["rows"].append({"t": t, "pp": [], "app": [list(a) for a in (app_link(course, x) for x in apps) if a]})
    if app_extra: g["app"] = [list(a) for a in (app_link(course, x) for x in app_extra) if a]
    return g

def lo_rows(path, groups_wanted):
    """Outcomes ('I can ...') from a 'New N5 Physics' outcomes docx as {code: text}."""
    d = docx.Document(path); out = {}
    for t in d.tables:
        for r in t.rows:
            c = [x.text.strip().replace("\n", " ") for x in r.cells]
            if re.match(r"^\d+\.\d+$", c[0]): out[c[0]] = [x for x in c[1:] if x][0].rstrip(".")
    return out

EX = lambda c, rel: parse_extract(c, os.path.join(P, rel))
N5X = "N5/Assessment/Past paper extracts/N5phys_%s_Past_Paper_Questions.docx"
HX = "Higher/Assessment/Past paper extracts/Hphys_%s_Past_Paper_Questions.docx"
NEW = os.path.join(P, "N5/New N5 Physics/%s Learning Outcomes.docx")

N5 = {}; H = {}
# ---- existing documents (links read from them)
n5pre = parse_lo_doc("n5", os.path.join(P, "N5/Prelim/Learning outcomes/N5phys_Prelim_Learning_Outcomes.docx"))
sel = lambda pre: [g for g in n5pre if g["name"].startswith(pre)]
N5["2026-09-21"] = {"title": "Dynamics test", "groups": sel("Dynamics")}
N5["2026-11-09"] = {"title": "Electricity test", "groups": sel("Electricity")}
N5["2026-11-23"] = {"title": "Properties of Matter test", "groups": sel("Properties of matter")}
N5["2026-12-07"] = {"title": "Prelim exams", "groups": n5pre}
N5["2027-04-12"] = {"title": "Supplementary prelim", "groups": n5pre}

# ---- N5 Waves, Radiation, Space (outcomes from the New N5 Physics documents)
w = lo_rows(NEW % "05 Waves", None)
WPB = "Wave Parameters and Behaviours"
N5["2027-01-18"] = {"title": "Waves test", "groups": [
 group_from_outcomes("n5", "Waves: wave parameters and behaviours", [(w[c], a) for c, a in [
  ("1.1", [WPB + ": 3 — Describing Waves and Diffraction"]), ("1.2", [WPB + ": 3 — Describing Waves and Diffraction"]),
  ("1.3", [WPB + ": 3 — Describing Waves and Diffraction"]), ("1.4", [WPB + ": 3 — Describing Waves and Diffraction"]),
  ("1.5", [WPB + ": 2 — Amplitude, Wavelength and Frequency"]),
  ("1.6", ["Wave Speed", "Period & Frequency", "Waves Combined", WPB + ": 1 — Echoes"]),
  ("1.7", [WPB + ": 3 — Describing Waves and Diffraction"]), ("1.8", [WPB + ": 3 — Describing Waves and Diffraction"]),
  ("1.9", [WPB + ": 3 — Describing Waves and Diffraction"])]],
  pp=EX("n5", N5X % "Wave_Parameters_and_Behaviours"), app_extra=["Waves: Definitions"] if False else None),
 group_from_outcomes("n5", "Waves: electromagnetic spectrum", [(w[c], a) for c, a in [
  ("2.1", ["Electromagnetic Spectrum: 2 — Bands, Detectors and Uses"]), ("2.2", ["Electromagnetic Spectrum: 2 — Bands, Detectors and Uses"]),
  ("2.3", ["Electromagnetic Spectrum: 1 — Calculations (v = fλ, d = vt)", "Electromagnetic Spectrum: 2 — Bands, Detectors and Uses"])]],
  pp=EX("n5", N5X % "Electromagnetic_Spectrum")),
 group_from_outcomes("n5", "Waves: refraction of light", [(w[c], a) for c, a in [
  ("3.1", ["Refraction of Light: 1 — Explaining Refraction"]), ("3.2", ["Refraction of Light: 1 — Explaining Refraction", "Refraction of Light: 2 — Wavelength in a Medium"]),
  ("3.3", ["Refraction of Light: 1 — Explaining Refraction"])]], pp=EX("n5", N5X % "Refraction_of_Light"))]}

r = lo_rows(NEW % "06 Radiation", None); NR = "Nuclear Radiation and Dosimetry"; HF = "Half-Life, Fission and Fusion"
RAD = NR + ": 2 — Radiation, Ionisation and Uses"; DOSE = NR + ": 1 — Absorbed and Equivalent Dose"
N5["2027-03-01"] = {"title": "Radiation test", "groups": [
 group_from_outcomes("n5", "Radiation: nuclear radiation and dosimetry", [(r[c], a) for c, a in [
  ("1.1", [RAD]), ("1.2", [RAD]), ("1.3", [RAD]), ("1.4", ["Activity", HF + ": 1 — Activity and Half-Life"]), ("1.5", ["Activity", HF + ": 1 — Activity and Half-Life"]),
  ("1.6", [RAD]), ("1.7", [RAD]), ("1.8", ["Dose", DOSE]), ("1.9", ["Dose", DOSE]), ("1.10", [DOSE, RAD]), ("1.11", [DOSE, RAD]), ("1.12", [RAD])]],
  pp=EX("n5", N5X % "Nuclear_Radiation_and_Dosimetry")),
 group_from_outcomes("n5", "Radiation: half-life, fission and fusion", [(r[c], a) for c, a in [
  ("1.13", ["Half-Life", HF + ": 1 — Activity and Half-Life"]), ("1.14", ["Half-Life", HF + ": 1 — Activity and Half-Life"]),
  ("1.15", [HF + ": 3 — Half-Life, Fission and Fusion Explained"]), ("1.16", [HF + ": 2 — Power from Fission", HF + ": 3 — Half-Life, Fission and Fusion Explained"]),
  ("1.17", [HF + ": 3 — Half-Life, Fission and Fusion Explained"])]], pp=EX("n5", N5X % "Half-Life_Fission_and_Fusion"))]}

s = lo_rows(NEW % "02 Space", None); SE = "Space Exploration"; CO = "Cosmology"
N5["2027-03-15"] = {"title": "Space test", "groups": [
 group_from_outcomes("n5", "Space exploration", [(s[c], a) for c, a in [
  ("1.1", [CO + ": 3 — Big Bang, Telescopes and Spectra"]), ("1.2", [SE + ": 3 — Satellites and Space Travel"]),
  *[(f"1.{i}", [SE + ": 3 — Satellites and Space Travel"]) for i in range(3, 14)],
  ("1.14", [SE + ": 2 — Rocket Launch (F = ma)"]), ("1.15", [SE + ": 1 — Weight on Other Planets"])]],
  pp=EX("n5", N5X % "Space_Exploration")),
 group_from_outcomes("n5", "Cosmology", [(s[c], a) for c, a in [
  ("2.1", [CO + ": 1 — Light-Years", CO + ": 2 — Light Travel Time"]), *[(f"2.{i}", [CO + ": 3 — Big Bang, Telescopes and Spectra"]) for i in range(2, 7)]]],
  pp=EX("n5", N5X % "Cosmology"))]}

# ---- Higher (links read from the documents)
HL = "Higher/Assessment/Unit assessments/Learning outcomes/Hphys_%s_Learning_Outcomes.docx"
odu1 = parse_lo_doc("higher", os.path.join(P, HL % "ODU_Part_1_Assessment")); odu2 = parse_lo_doc("higher", os.path.join(P, HL % "ODU_Part_2_Assessment"))
pw = parse_lo_doc("higher", os.path.join(P, HL % "Particles_and_Waves_Mixed_Assessment"), keep=lambda n: n != "Whole unit")
hpre = parse_lo_doc("higher", os.path.join(P, "Higher/Prelim/Learning outcomes/Hphys_Prelim_Learning_Outcomes.docx"))
H["2026-09-14"] = {"title": "ODU test 1", "groups": odu1}
H["2026-10-05"] = {"title": "ODU test 2", "groups": odu2}
H["2026-11-23"] = {"title": "Particles and waves test", "groups": pw}
for d in ("2026-12-07", "2026-12-14", "2027-03-22"): H[d] = {"title": "Prelim exams" if d != "2027-03-22" else "Supplementary prelim", "groups": hpre}

# ---- Higher Electricity (outcomes from the course specification, Electricity)
E = lambda t: t
EL = "Monitoring and Measuring AC"; CP = "Current, Potential Difference, Power and Resistance"; ES = "Electrical Sources and Internal Resistance"; CA = "Capacitors"; SP = "Semiconductors and p-n Junctions"
H["2027-02-08"] = {"title": "Electricity test", "groups": [
 group_from_outcomes("higher", "Monitoring and measuring a.c.", [
  ("I can find the peak voltage, peak-to-peak voltage, period and frequency of an a.c. supply from an oscilloscope trace.", [EL + ": 2 — Oscilloscope Traces"]),
  ("I can use the relationship between peak and r.m.s. values of voltage and current to solve problems.", [EL + ": 1 — Peak and r.m.s. Values"]),
  ("I can explain what a.c. and r.m.s. values are, and why the r.m.s. value is used.", [EL + ": 3 — Explaining AC"])], pp=EX("higher", HX % "Monitoring_and_Measuring_AC")),
 group_from_outcomes("higher", "Current, potential difference, power and resistance", [
  ("I can use V = IR, P = IV = I²R = V²/R and the rules for resistors in series and parallel to solve multi-step circuit problems.", [CP + ": 1 — Resistor Networks and Power"]),
  ("I can use potential divider circuits to set and control voltages, and solve problems with them.", [CP + ": 2 — Potential Dividers"]),
  ("I can explain what happens to the readings in a circuit when a switch is closed or a resistance changes.", [CP + ": 3 — Explaining Circuit Changes"])],
  pp=EX("higher", HX % "Current_Potential_Difference_Power_and_Resistance")),
 group_from_outcomes("higher", "Electrical sources and internal resistance", [
  ("I can explain the terms EMF, internal resistance, lost volts, terminal potential difference, ideal supply, short circuit and open circuit.", [ES + ": 3 — e.m.f. and t.p.d. Explained"]),
  ("I can use E = V + Ir and V = IR to solve problems about EMF, lost volts, t.p.d., current and resistance.", [ES + ": 1 — E = V + Ir"]),
  ("I can describe an experiment to measure the EMF and internal resistance of a cell, and find them and the short-circuit current from a graph.", [ES + ": 2 — V–I Graphs"])],
  pp=EX("higher", HX % "Electrical_Sources_and_Internal_Resistance")),
 group_from_outcomes("higher", "Capacitors", [
  ("I can use C = Q/V and Q = It to solve problems about capacitance, charge, potential difference and charging current.", [CA + ": 1 — Charge and Capacitance"]),
  ("I can find the energy stored in a capacitor from the area under a charge–potential difference graph and use E = ½QV = ½CV² = ½Q²/C.", [CA + ": 2 — Energy Stored"]),
  ("I can describe how current and potential difference change with time as a capacitor charges and discharges, and the effect of resistance and capacitance on the curves.", [CA + ": 3 — Charging and Discharging"])],
  pp=EX("higher", HX % "Capacitors")),
 group_from_outcomes("higher", "Semiconductors and p-n junctions", [
  ("I can use the conduction band and valence band to explain the electrical properties of conductors, insulators and semiconductors.", [SP + ": 2 — Band Theory"]),
  ("I can explain doping and p-type and n-type semiconductors, and how a p-n junction works.", [SP + ": 2 — Band Theory"]),
  ("I can describe forward and reverse bias, how an LED emits photons and how a solar cell produces a potential difference.", [SP + ": 1 — LED Photons and Band Gaps"])],
  pp=EX("higher", HX % "Semiconductors_and_p-n_Junctions"))]}

# ---- Assignment weeks: the assignment helper sections
def helper(course, sec): return [["Practise this in the assignment helper", f"{HELPER}?course={course}#practice/{sec}"]]
N5A = [("title", "I can write an informative title for my report."), ("aim", "I can write an aim that describes the purpose of my investigation."),
 ("physics", "I can write the underlying physics relevant to my aim, in my own words."), ("procedure", "I can write a brief description of how I collected my data."),
 ("table", "I can record repeated raw data and present it, with means and calculated values, in a table with headings and units."),
 ("graph", "I can draw a graph with suitable scales, labels and units, accurate points and a line of best fit."),
 ("comparison", "I can compare my results with data from a source and give a reference for it."),
 ("conclusion", "I can write a conclusion that relates to my aim and is supported by all the data."),
 ("evaluation", "I can identify a factor that affected my results and say what could be done about it.")]
HA = [("title", "I can write a clear, concise report with an informative title."), ("aim", "I can write an aim that says clearly what I will determine or verify."),
 ("physics", "I can write the underlying physics relevant to my aim, in my own words."), ("approach", "I can summarise the approach I used, naming the instruments."),
 ("table", "I can record sufficient repeated raw data and present it, with means and derived values, in a correct table."),
 ("uncert", "I can estimate scale reading uncertainties and calculate random uncertainties."),
 ("graph", "I can draw a scatter graph with suitable scales, labels and units, accurate points and a line of best fit."),
 ("source", "I can use data from a second source or experiment, and cite and reference it."),
 ("analysis", "I can analyse my data, for example by finding and using the gradient of my line."),
 ("conclusion", "I can write a conclusion that relates to my aim and is supported by all the data."),
 ("evaluation", "I can write justified evaluative statements about my investigation.")]
def assign(course, items, only=None):
    rows = [{"t": t, "pp": [], "app": helper(course, sec)} for sec, t in items if not only or sec in only]
    rows.append({"t": "I can complete a whole practice assignment on a virtual experiment and mark it myself.", "pp": [], "app": [["Full virtual assignment", f"{HELPER}?course={course}#lab"]]})
    return [{"name": "Assignment skills", "rows": rows, "note": "There are no past paper questions for the assignment: it is not sat on a paper."}]
N5["2027-01-25"] = {"title": "Practice assignment", "groups": assign("n5", N5A)}
N5["2027-02-01"] = {"title": "Assignment: research", "groups": assign("n5", N5A, {"aim", "procedure", "table", "graph", "comparison"})}
N5["2027-02-08"] = {"title": "Assignment: report", "groups": assign("n5", N5A)}
H["2027-02-15"] = {"title": "Assignment: practical preparation", "groups": assign("higher", HA, {"aim", "approach", "table", "uncert", "graph", "source"})}
H["2027-03-08"] = {"title": "Assignment: report", "groups": assign("higher", HA)}

out = {"n5": N5, "higher": H}
json.dump(out, open(os.path.join(here, "outcomes_data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for c, D in out.items():
    for d, a in D.items():
        n = sum(len(g["rows"]) for g in a["groups"]); npp = sum(len(r["pp"]) for g in a["groups"] for r in g["rows"]) + sum(len(g.get("pp", [])) for g in a["groups"])
        napp = sum(len(r["app"]) for g in a["groups"] for r in g["rows"])
        print(c, d, a["title"], "| outcomes", n, "| pp links", npp, "| app links", napp)
print("PROBLEMS:", len(problems)); [print(" ", p) for p in problems[:40]]
