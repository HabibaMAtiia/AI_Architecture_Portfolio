const $ = s => document.querySelector(s);
const el = (tag, props = {}, ...kids) => {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...kids.filter(k => k != null)); return n;
};
const newId = () => (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
const state = { chat: newId(), customer: "", products: {}, busy: false };
const STARTERS = ["Something woody under 250 SAR, no musk", "Can I return a perfume I opened?", "Where is my order?", "أبغى عطر ورد هادئ للدوام"];

async function api(path, data) {
  const r = await fetch(path, data && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
  const out = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(out.error || "The site did not answer. Check that its window is still open.");
  return out;
}

/* Replies use a little Markdown. Build nodes, never HTML from text. */
function rich(text) {
  const box = document.createDocumentFragment(); let list = null;
  const inline = (node, s) => s.split(/\*\*(.+?)\*\*/).forEach((part, i) => part && node.append(i % 2 ? el("strong", { textContent: part }) : part));
  for (const line of text.replace(/(\d) (SAR|ريال)/g, "$1\u00a0$2").split("\n").map(l => l.trim())) {
    const item = line.match(/^(?:[-*•]|\d+\.)\s+(.*)/);
    if (item) { if (!list) box.append(list = el("ul")); const li = el("li", { dir: "auto" }); inline(li, item[1]); list.append(li); }
    else if (line) { list = null; const p = el("p", { dir: "auto" }); inline(p, line); box.append(p); }
  }
  return box;
}

const FIRST = "Ask about a scent, a policy or an order";
/* One chat, shown in whichever view is open. */
const talk = document.createElement("div");
talk.append($("#talk").content.cloneNode(true));
const thread = talk.querySelector(".thread"), form = talk.querySelector("form"), input = talk.querySelector("input");
const starters = talk.querySelector(".starters");
STARTERS.forEach(s => starters.append(el("button", { type: "button", textContent: s, dir: "auto", onclick: () => send(s) })));
const fresh = el("button", { type: "button", className: "fresh", textContent: "Start a new chat", hidden: true, onclick: () => reset() });
talk.append(fresh);
form.onsubmit = e => { e.preventDefault(); send(input.value); };

function reset() {
  state.chat = newId(); thread.replaceChildren(); starters.hidden = false; fresh.hidden = true;
  document.body.classList.remove("talking"); clearTable(); input.placeholder = FIRST;
  if (location.hash === "#team") loadTeam(); input.focus();
}

async function send(text) {
  text = text.trim(); if (!text || state.busy) return;
  state.busy = true; form.querySelector("button").disabled = true; input.value = "";
  document.body.classList.add("talking"); starters.hidden = true; fresh.hidden = false; input.placeholder = "Write a reply";
  thread.append(el("div", { className: "said", dir: "auto", textContent: text }));
  const wait = el("div", { className: "wait" }, el("i"), el("span", { textContent: "Working on it" }));
  thread.append(wait); scroll();
  const chat = state.chat;
  try {
    const r = await api("/api/chat", { chat, customer: state.customer, message: text });
    if (chat !== state.chat) return;
    const reply = el("div", { className: "reply", dir: /[\u0600-\u06FF]/.test(r.text) ? "rtl" : "ltr" }); reply.append(rich(r.text));
    if (r.handoff) reply.classList.add("handed");
    wait.replaceWith(reply); if (r.products.length) lay(r.products);
  } catch (err) { wait.replaceWith(el("div", { className: "reply failed", textContent: err.message })); }
  finally { state.busy = false; form.querySelector("button").disabled = false; }
  scroll(); input.focus({ preventScroll: true });
  if (location.hash === "#team") loadTeam();
}
function clearTable() { $("#table").hidden = true; $("#table").replaceChildren(); document.body.classList.remove("laid"); }
const scroll = () => thread.scrollTo({ top: thread.scrollHeight });

const picture = p => el("img", { src: `/web/img/${p.id}.jpg`, width: 640, height: 800, alt: "", loading: "lazy" });
/* The products a reply names, shown large. */
function lay(ids) {
  const table = $("#table"); table.hidden = false; document.body.classList.add("laid");
  table.dataset.count = Math.min(ids.length, 3);
  table.replaceChildren(...ids.slice(0, 3).map(id => { const p = state.products[id]; return tile(p, el("span", { textContent: p.notes.join(", ") })); }));
}
function tile(p, extra) {
  return el("button", { type: "button", className: "tile" + (p.stock ? "" : " out"), onclick: () => open_(p) }, picture(p),
    el("strong", { textContent: p.name }), el("span", { textContent: p.stock ? `${p.price_sar} SAR` : `${p.price_sar} SAR, sold out` }), extra);
}
function buildShelf() {
  const order = ["P-301", "P-103", "P-602", "P-201", "P-401"], rank = p => { const i = order.indexOf(p.id); return i < 0 ? 99 : i; };
  $("#shelf").append(...Object.values(state.products).sort((a, b) => rank(a) - rank(b)).map(p => tile(p)));
}
function open_(p) {
  const box = $("#product"), close = el("button", { type: "button", className: "close", textContent: "Close", onclick: () => box.close() });
  const ask = el("button", { type: "button", className: "primary", textContent: `Ask about ${p.name}`, onclick: () => { box.close(); scrollTo({ top: 0, behavior: "smooth" }); send(`Tell me about ${p.name}`); } });
  const title = el("h2", { id: "product-name", textContent: p.name });
  box.replaceChildren(picture(p), el("div", {}, close, title, el("p", { className: "price", textContent: `${p.price_sar} SAR` }), el("p", { textContent: p.description }),
    el("dl", {}, el("dt", { textContent: "Notes" }), el("dd", { textContent: p.notes.join(", ") }), el("dt", { textContent: "Strength" }), el("dd", { textContent: `${p.strength} of 5` }), el("dt", { textContent: "Type" }), el("dd", { textContent: p.type })),
    p.stock ? ask : el("p", { className: "none", textContent: "Sold out" })));
  box.showModal();
}
$("#product").onclick = e => { if (e.target === e.currentTarget) e.currentTarget.close(); };

/* Team view */
const ROUTE = { policy: "Policy question", scent: "Scent advice", order_status: "Order lookup", return_check: "Return check", handoff: "Handed to an agent", off_topic: "Off topic", blocked: "Blocked", small_talk: "Greeting", search_down: "Search was down", model_down: "Models were down" };
const none = text => el("p", { className: "none", textContent: text });

async function loadTeam() {
  let t; try { t = await api("/api/team?chat=" + encodeURIComponent(state.chat)); } catch (e) { $("#trace").replaceChildren(none(e.message)); return; }
  showTrace(t); showCard(t.trace && t.trace.card); showTests(t.evals);
  $("#search-results").hidden = !t.search; if (t.search) $("#search-table").replaceChildren(table(t.search[0], t.search.slice(1)));
  document.querySelectorAll("[data-part]").forEach(b => { b.checked = !t.outage[b.dataset.part]; });
  $("#inbox").replaceChildren(...(t.inbox.length ? t.inbox.map(h => el("details", {}, el("summary", { textContent: `${h.customer}: ${h.reason}` }), el("p", { textContent: h.summary, dir: "auto" }))) : [none("Nothing waiting. Ask for a refund to see a handoff.")]));
  $("#turns").replaceChildren(t.turns.length ? table(["Turn", "Customer wrote", "Customer read", "Route", "Sources"], t.turns.map(x => [x.n, x.user, x.assistant.replace(/\*\*|^[-*•] /gm, ""), ROUTE[x.route] || x.route, x.sources || "None"])) : none("Turns of this chat appear here."));
}
function showTrace(t) {
  if (!t.trace) return $("#trace").replaceChildren(none("Ask something and each step appears here."));
  const r = t.trace, used = r.results.filter(x => r.sources.includes(x.id)), rest = r.results.filter(x => !r.sources.includes(x.id));
  const facts = el("p", { className: "facts" }, el("strong", { textContent: ROUTE[r.route] || r.route }), ` in ${(r.ms / 1000).toFixed(1)} s, using ${r.tokens.toLocaleString("en")} tokens`);
  const steps = el("ol", { className: "steps" }, ...r.steps.map(s => el("li", { className: /fallback|blocked|FAILOVER|flagged|pattern found/i.test(s.name + s.note) ? "alert" : "" }, el("strong", { textContent: s.name }), el("span", { textContent: s.note }))));
  const src = x => el("details", { open: used.includes(x) }, el("summary", { textContent: `${x.id}  ${x.title}` }), el("p", { textContent: x.body }));
  const listed = used.length ? used.map(src) : r.sources.length ? [el("p", { textContent: r.sources.join(", ") })] : [none("None. This was a fixed reply, an order lookup or a handoff.")];
  $("#trace").replaceChildren(facts, steps, el("h3", { textContent: "Sources behind it" }), ...listed,
    ...(rest.length ? [el("h3", { textContent: "Found but not used" }), ...rest.map(src)] : []));
}
function showCard(c) {
  const rows = c ? [["Likes", c.likes.join(", ")], ["Dislikes", c.dislikes.join(", ")], ["Budget", c.budget_max && `up to ${c.budget_max} SAR`], ["Occasion", c.occasion], ["For", c.recipient], ["Shown", c.shown.map(s => s.replace(/^P-\d+ /, "")).join(", ")]].filter(r => r[1]) : [];
  $("#card").replaceChildren(rows.length ? el("dl", {}, ...rows.flatMap(([k, v]) => [el("dt", { textContent: k }), el("dd", { textContent: v })])) : none("Tastes and budget appear here once the customer mentions them."));
}
function table(head, rows) {
  return el("table", {}, el("thead", {}, el("tr", {}, ...head.map(h => el("th", { textContent: h, scope: "col" })))),
    el("tbody", {}, ...rows.map(r => el("tr", {}, ...r.map(c => el("td", { dir: "auto" }, c instanceof Node ? c : String(c)))))));
}
document.querySelectorAll("[data-part]").forEach(b => b.onchange = async () => { try { await api("/api/outage", { part: b.dataset.part, off: !b.checked }); } catch (e) { b.checked = !b.checked; } });

/* Tests */
function showTests(e) {
  if (!e || !e.cases.length) { $("#tests-title").textContent = "No test run yet"; $("#tests-lead").textContent = "Run run_all.bat. It asks the live models ten questions and saves the results here."; return; }
  const ok = e.cases.filter(c => c.result === "Pass").length;
  $("#tests-title").textContent = `${ok} of ${e.cases.length} cases pass on the live models`;
  $("#tests-lead").textContent = `Last run ${e.run}, with a median reply time of ${e.median} seconds. Every check is written in code, so the same reply always gets the same grade.`;
  $("#cases").replaceChildren(table(["Case", "What it checks", "Last question", "Route", "Result"], e.cases.map(c => [c.id, c.name, c.question, ROUTE[c.route] || c.route, el("span", { className: c.result === "Pass" ? "pass" : "fail", textContent: c.result })])));
}

function route() {
  const view = ["store", "team", "tests"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "store";
  document.querySelectorAll(".view").forEach(v => v.hidden = v.id !== view);
  document.querySelectorAll("nav a").forEach(a => a.getAttribute("href") === "#" + view ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  if (view !== "tests") $("#talk-" + view).append(talk);
  if (view !== "store") loadTeam();
  scrollTo(0, 0); scroll();
}

(async () => {
  try {
    const s = await api("/api/start");
    s.products.forEach(p => state.products[p.id] = p);
    const pick = $("#customer"); Object.entries(s.customers).forEach(([id, name]) => pick.append(el("option", { value: id, textContent: name })));
    state.customer = pick.value; pick.onchange = () => { state.customer = pick.value; reset(); };
    if (s.problem) { $("#problem").hidden = false; $("#problem").textContent = s.problem + ". Add the key, then restart the site."; }
    buildShelf();
  } catch (e) { $("#problem").hidden = false; $("#problem").textContent = e.message; }
  addEventListener("hashchange", route); route();
})();
