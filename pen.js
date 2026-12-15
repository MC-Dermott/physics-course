// Write-on-the-page pen: a floating toolbar and a transparent canvas over the page. Strokes are kept in page
// coordinates so they scroll with the content. Nothing is saved or sent.
// penInit({win, scroller, pdf, mount, onRoute}) — win: the window to write over; scroller: element that scrolls
// (null = the window); pdf: show the Save-as-PDF button; mount: element to put the Pen button in (else it floats top right).
// Shared by s3-physics-site and the N5physics app (core/data/pen.js is a copy: keep them the same).
function penInit(o) {
  o = o || {};
  const win = o.win || window, doc = win.document, sc = o.scroller || null;
  if (win.__pen) return; win.__pen = true;
  const COLS = {ink: null, red: "#d62828", blue: "#1d4ed8", green: "#15803d"};
  let strokes = [], cur = null, tool = "pen", color = "ink", on = false, hand = false;
  const ptrs = new Map();
  const mk = (t, p) => Object.assign(doc.createElement(t), p || {});
  const cv = mk("canvas", {id: "pen-canvas"}); cv.setAttribute("aria-hidden", "true");
  const bar = mk("div", {id: "pen-bar"}); bar.setAttribute("role", "toolbar"); bar.setAttribute("aria-label", "Pen"); bar.hidden = true;
  const B = (id, label, html) => `<button type="button" data-k="${id}" aria-label="${label}" title="${label}">${html}</button>`;
  bar.innerHTML = B("hand", "Use the page (scroll and tap) instead of writing", "✋") + "<i></i>" +
    B("pen:ink", "Pen", '<b class="dot" style="background:#111"></b>') + B("pen:red", "Red pen", '<b class="dot" style="background:#d62828"></b>') +
    B("pen:blue", "Blue pen", '<b class="dot" style="background:#1d4ed8"></b>') + B("pen:green", "Green pen", '<b class="dot" style="background:#15803d"></b>') +
    B("hl", "Highlighter", '<b class="hl"></b>') + B("rub", "Rubber", "⌫") + "<i></i>" + B("undo", "Undo", "↶") + B("clear", "Clear all writing on this page", "🗑") +
    (o.pdf ? B("pdf", "Save this page with your writing as a PDF", "⤓ <span>PDF</span>") : "") + B("close", "Close the pen", "✕ <span>Close</span>");
  const css = mk("style", {textContent: `#pen-canvas{position:fixed;inset:0;width:100vw;height:100vh;z-index:999991;touch-action:none;cursor:crosshair;display:none}
#pen-canvas.on{display:block}#pen-canvas.hand{pointer-events:none}
#pen-bar{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:999995;display:flex;align-items:center;gap:4px;padding:6px 8px;border-radius:999px;background:#1f2933;color:#fff;box-shadow:0 6px 24px rgba(0,0,0,.3);max-width:calc(100vw - 16px)}
#pen-bar[hidden]{display:none}
#pen-bar button{all:unset;cursor:pointer;min-width:36px;height:36px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;gap:4px;font:600 14px system-ui,sans-serif;color:#fff;padding:0 4px;box-sizing:border-box}
#pen-bar button:focus-visible{outline:2px solid #fff;outline-offset:2px}
#pen-bar button.sel{background:rgba(255,255,255,.25)}
#pen-bar button[data-k=close],#pen-bar button[data-k=pdf]{border-radius:999px;padding:0 10px}
#pen-bar i{width:1px;height:22px;background:rgba(255,255,255,.3);margin:0 2px}
#pen-bar .dot{width:18px;height:18px;border-radius:50%;border:2px solid #fff;box-sizing:border-box}
#pen-bar .hl{width:18px;height:10px;background:#facc15;border-radius:2px}
@media(max-width:620px){#pen-bar button[data-k=close] span,#pen-bar button[data-k=pdf] span{display:none}}
.pen-open.pen-float{position:fixed;top:10px;right:10px;z-index:999999;padding:6px 12px;border-radius:999px;border:1px solid #999;background:#fff;color:#111;font:600 14px system-ui,sans-serif;cursor:pointer}
.pen-open.pen-float[aria-pressed=true]{background:#dbeafe;border-color:#1d4ed8}
@media print{#pen-bar,#pen-canvas,.pen-open{display:none!important}}`});
  doc.head.appendChild(css); doc.body.append(cv, bar);
  const ctx = cv.getContext("2d");
  const inkCol = () => win.getComputedStyle(sc || doc.body).color;
  // page coordinates: relative to the content's top-left corner, whatever scrolls
  const origin = () => { if (!sc) return [-win.scrollX, -win.scrollY]; const r = sc.getBoundingClientRect(); return [r.left - sc.scrollLeft, r.top - sc.scrollTop]; };
  const pt = e => { const [ox, oy] = origin(); return [e.clientX - ox, e.clientY - oy]; };
  const scrollBy = (dx, dy) => (sc || win).scrollBy(dx, dy);
  const dark = () => { const m = (inkCol().match(/\d+/g) || []).map(Number); return m.length > 2 && m[0] + m[1] + m[2] > 380; };
  function size() { const r = win.devicePixelRatio || 1; cv.width = win.innerWidth * r; cv.height = win.innerHeight * r; ctx.setTransform(r, 0, 0, r, 0, 0); draw(); }
  function paint(s) {
    if (!s.pts.length) return;
    const [ox, oy] = origin(); ctx.save(); ctx.lineCap = ctx.lineJoin = "round";
    ctx.strokeStyle = s.tool === "hl" ? "#facc15" : (COLS[s.color] || inkCol());
    ctx.globalAlpha = s.tool === "hl" ? .4 : 1; ctx.lineWidth = s.tool === "hl" ? 18 : 3;
    if (s.tool === "hl") ctx.globalCompositeOperation = dark() ? "screen" : "multiply";
    ctx.beginPath(); const p0 = s.pts[0]; ctx.moveTo(p0[0] + ox, p0[1] + oy);
    if (s.pts.length === 1) ctx.lineTo(p0[0] + ox + .1, p0[1] + oy);
    for (let i = 1; i < s.pts.length; i++) ctx.lineTo(s.pts[i][0] + ox, s.pts[i][1] + oy);
    ctx.stroke(); ctx.restore();
  }
  function draw() { ctx.clearRect(0, 0, win.innerWidth, win.innerHeight); strokes.forEach(paint); if (cur) paint(cur); }
  function erase(p) {
    const n = strokes.length; strokes = strokes.filter(s => !s.pts.some(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < 14)); if (strokes.length !== n) draw();
  }
  let lastMid = null;
  const mid = () => { let x = 0, y = 0; ptrs.forEach(p => { x += p.clientX; y += p.clientY; }); return [x / ptrs.size, y / ptrs.size]; };
  cv.addEventListener("pointerdown", e => {
    if (e.pointerType === "mouse" && e.button) return;
    ptrs.set(e.pointerId, e); cv.setPointerCapture(e.pointerId);
    if (e.pointerType === "touch" && ptrs.size >= 2) { cur = null; draw(); lastMid = mid(); return; }
    if (tool === "rub") { cur = null; erase(pt(e)); return; }
    cur = {tool, color, pts: [pt(e)]}; draw();
  });
  cv.addEventListener("pointermove", e => {
    if (!ptrs.has(e.pointerId)) return;
    ptrs.set(e.pointerId, e);
    if (ptrs.size >= 2) { const m = mid(); if (lastMid) scrollBy(lastMid[0] - m[0], lastMid[1] - m[1]); lastMid = m; draw(); return; }
    if (tool === "rub") { if (e.buttons || e.pointerType !== "mouse") erase(pt(e)); return; }
    if (!cur) return;
    (e.getCoalescedEvents ? e.getCoalescedEvents() : [e]).forEach(c => cur.pts.push(pt(c))); draw();
  });
  const up = e => { if (!ptrs.delete(e.pointerId)) return; lastMid = null; if (cur) { strokes.push(cur); cur = null; draw(); } };
  cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
  cv.addEventListener("wheel", e => { scrollBy(e.deltaX, e.deltaY); e.preventDefault(); }, {passive: false});
  (sc || win).addEventListener("scroll", draw, {passive: true}); win.addEventListener("resize", size);
  if (!o.keepOnRoute) win.addEventListener("hashchange", () => { strokes = []; cur = null; draw(); });
  function sync() {
    cv.classList.toggle("on", on); cv.classList.toggle("hand", hand); bar.hidden = !on;
    cv.style.cursor = tool === "rub" ? "cell" : "crosshair";
    bar.querySelectorAll("button").forEach(b => { const k = b.dataset.k; b.classList.toggle("sel", hand ? k === "hand" : (k === "pen:" + color && tool === "pen") || (k === tool && (k === "hl" || k === "rub"))); });
    doc.querySelectorAll(".pen-open").forEach(b => b.setAttribute("aria-pressed", on));
  }
  bar.addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return; const k = b.dataset.k;
    if (k === "hand") hand = !hand;
    else if (k.startsWith("pen:")) { tool = "pen"; color = k.slice(4); hand = false; }
    else if (k === "hl" || k === "rub") { tool = k; hand = false; }
    else if (k === "undo") { strokes.pop(); draw(); }
    else if (k === "pdf") { savePdf(); return; }
    else if (k === "clear") { strokes = []; draw(); }
    else if (k === "close") { on = false; strokes = []; draw(); }
    sync();
  });
  // Save as PDF: the page is printed as ONE tall page the same width as the screen, with the writing laid over it in
  // an SVG, so it lines up. Chrome and Edge honour the page size; Safari may split it into pages. (Window-scrolling pages only.)
  function savePdf() {
    const de = doc.documentElement, W = Math.max(de.scrollWidth, win.innerWidth), H = Math.max(de.scrollHeight, doc.body.scrollHeight);
    const ns = "http://www.w3.org/2000/svg", svg = doc.createElementNS(ns, "svg");
    svg.id = "pen-print"; svg.setAttribute("width", W); svg.setAttribute("height", H); svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    strokes.forEach(s => {
      const pl = doc.createElementNS(ns, "polyline"), hl = s.tool === "hl";
      pl.setAttribute("points", (s.pts.length === 1 ? [s.pts[0], [s.pts[0][0] + .1, s.pts[0][1]]] : s.pts).map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" "));
      pl.setAttribute("fill", "none"); pl.setAttribute("stroke-linecap", "round"); pl.setAttribute("stroke-linejoin", "round");
      pl.setAttribute("stroke", hl ? "#facc15" : (COLS[s.color] || inkCol())); pl.setAttribute("stroke-width", hl ? 18 : 3);
      if (hl) { pl.setAttribute("opacity", .4); pl.style.mixBlendMode = "multiply"; }
      svg.appendChild(pl);
    });
    const st = mk("style", {textContent: `@media print{@page{size:${W}px ${H}px;margin:0}html,body{width:${W}px!important;min-height:0!important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{position:relative}header{display:block!important}.btn{display:inline-block!important}.btn.tick{display:inline-flex!important}
#pen-print{position:absolute;left:0;top:0;z-index:2147483000;pointer-events:none}#pen-bar,#pen-canvas,.pen-open{display:none!important}}
@media screen{#pen-print{display:none}}`});
    doc.head.appendChild(st); doc.body.appendChild(svg);
    const done = () => { st.remove(); svg.remove(); win.removeEventListener("afterprint", done); };
    win.addEventListener("afterprint", done);
    setTimeout(() => win.print(), 50);
  }
  function open() { on = !on; hand = false; if (!on) { strokes = []; draw(); } size(); sync(); }
  win.penToggle = open;
  const btn = mk("button", {type: "button", className: "btn pen-open", textContent: "✏ Pen", title: "Write on the page"}); btn.addEventListener("click", open);
  const mount = o.mount || doc.querySelector(".tools");
  if (mount) mount.insertBefore(btn, mount.firstChild); else { btn.className = "pen-open pen-float"; doc.body.appendChild(btn); }
  if (o.place) { o.place(btn); win.setInterval(() => o.place(btn), 1000); }
  size();
}
if (typeof window !== "undefined" && typeof document !== "undefined" && !window.__PEN_MANUAL) penInit({pdf: true});
