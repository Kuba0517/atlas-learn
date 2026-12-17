"use strict";
const $ = id => document.getElementById(id);
const esc = value => String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
const icon = name => `<svg aria-hidden="true"><use href="#${name}"/></svg>`;
const dates = new Intl.DateTimeFormat("en-GB", {day:"numeric", month:"short", year:"numeric"});
const date = iso => dates.format(new Date(iso + "T12:00:00"));
const stages = ["Predict", "Explain", "Transfer"];
const phase = step => stages[step] || `Review ${step - 2}`;
const labels = {pass:"Demonstrated", now:"In progress", later:"Untested", idea:"Suggested"};
let data, lesson, selection = -1, view = "Map", chosen, onlyLessons = false;
const views = ["Today", "Lab", "Map", "Activity"];
let traceTurn;
let scale = 1, panX = 0, panY = 0;
const complete = item => item.step === stages.length + data.intervals.length;
const status = item => complete(item) ? "Completed" : !item.due ? "In progress" :
  item.question ? "Review due" : `Review ${date(item.due)}`;
const state = (item, index) => item.step > index ? "pass" : item.step === index ? "now" : "later";
const currentName = (item, i) => i < 0 ? item.goal : item.concepts[i % 3][i < 3 ? 0 : 1];

function entries(item) {
  return [item.goal, ...item.concepts.map(c => c[0]), ...item.concepts.map(c => c[1])];
}

function select(item, index = -1) {
  const change = lesson !== item || view !== "Map";
  lesson = item;
  selection = index;
  view = "Map";
  render();
  if (change) fit();
  if (matchMedia("(max-width: 800px)").matches) {
    $("detail").scrollIntoView({block:"start"});
  }
}

// Each spoke is an assessed concept. Its dashed continuation is an optional next topic.
const landscape = [
  [224,116, "M409 246 C304 246 329 116 224 116", "race"],
  [187,347, "M409 246 C312 246 302 347 187 347", "atomic"],
  [618,189, "M409 246 C521 246 492 189 618 189", "lease"],
  [84,221, "M224 116 C122 116 160 221 84 221", "eye"],
  [384,455, "M187 347 C293 347 267 455 384 455", "lock"],
  [747,347, "M618 189 C762 189 664 347 747 347", "token"],
];
const portrait = [
  [127, 46, "M194 185 C213 112 202 46 127 46"],
  [83, 277, "M194 185 C100 185 120 261 83 277"],
  [303, 83, "M194 185 C261 185 233 83 303 83"],
  [54, 158, "M127 46 C31 46 72 158 54 158"],
  [215, 349, "M83 277 C174 277 124 349 215 349"],
  [343, 259, "M303 83 C396 83 320 259 343 259"],
];
const narrow = () => $("viewport").clientWidth < 630;
function drawMap() {
  const small = narrow();
  const layout = small ? portrait : landscape;
  $("scene").classList.toggle("narrow",small);
  const names = entries(lesson);
  const counts = {};
  let paths = "", buttons = "";
  function node(index, kind, glyph) {
    const name = names[index + 1];
    const label = index === -1 ? status(lesson) : labels[kind];
    const badge = kind === "pass" ? icon("check") : kind === "now" ? "•" : "";
    buttons += `<button class="node ${kind}" data-node="${index}" title="${esc(name)} · ${label}"
      aria-label="${esc(name)}, ${label}" aria-pressed="${index === selection}">
      <span class="disc">${icon(glyph)}${badge ? `<i>${badge}</i>` : ""}</span>
      <span class="caption">${esc(name)}</span></button>`;
  }
  node(-1, "hub", "layers");
  layout.forEach(([,,d], i) => {
    if (!names[i + 1]) return;
    const kind = i > 2 ? "idea" : state(lesson, i);
    counts[kind] = (counts[kind] || 0) + 1;
    paths += `<path class="${kind}" d="${d}"/>`;
    node(i, kind, lesson.demo ? landscape[i][3] : ["search","map","layers"][i] || "book");
  });
  $("scene").innerHTML = `<svg class="links" viewBox="0 0 ${small ? '400 420' : '840 540'}" aria-hidden="true">${paths}</svg>${buttons}`;
  for (const button of $("scene").querySelectorAll("button")) {
    const idx = +button.dataset.node;
    const [x,y] = layout[idx] || (small ? [194,185] : [409,246]);
    button.style.left = x + "px";
    button.style.top = y + "px";
    button.onclick = event => {
      select(lesson, idx);
      if (event.detail === 0) $("detail").focus();
    };
  }
  $("legend").innerHTML = Object.entries(labels).filter(([k]) => counts[k])
    .map(([k,label]) => `<span class="${k}">${counts[k]} ${label.toLowerCase()}</span>`).join("");
  $("lessons").lastChild.textContent = data.lessons.length === 1 ? "1 lesson" : `${data.lessons.length} lessons`;
}

function progress() {
  return `<ol class="steps">${[...stages, "Review"].map((stage,i) => {
    const s = i === 3 ? (complete(lesson) ? "pass" : lesson.step >= 3 ? "now" : "later") : state(lesson, i);
    return `<li class="${s}" aria-label="${stage}, ${labels[s]}"><i>${s === "pass" ? icon("check") : ""}</i>${stage}</li>`;
  }).join("")}</ol>`;
}

const latestReview = item => item.attempts.findLast(a => a.step >= stages.length);
function practice() {
  const last = latestReview(lesson);
  const result = last ? `<p class="recall ${last.passed ? "pass" : "retry"}">Latest review · ${last.passed ? "Passed" : "Retry"} · ${date(last.date)}</p>` :
    lesson.due ? "<p class='recall later'>First review pending</p>" : "";
  if (complete(lesson)) return `<p>All ${data.intervals.length} reviews passed. Last recalled on ${date(lesson.attempts.at(-1).date)}.</p>`;
  if (!lesson.question) return `${result}<h3>Next review</h3><p>${date(lesson.due)}. Your question will appear here when it’s due.</p>`;
  return `${result}<h3>Up next <span>${phase(lesson.step)}</span></h3>
    <p>${esc(lesson.question)}</p>${commands("resume " + lesson.id)}`;
}

function commands(action) {
  return `<div class="commands">${["Codex","Devin / Claude Code"].map((client,i) => {
    const command = esc((i ? "/" : "$") + "learn " + action);
    return `<button data-command="${command}" title="Copy ${command}">${icon("copy")}${client}</button>`;
  }).join("")}</div><small>Copy a command for your local assistant.</small>`;
}

function evidence(attempts) {
  if (!attempts.length) return "<p>No attempts recorded yet.</p>";
  return attempts.slice().reverse().map(a => `<details class="attempt ${a.passed ? "pass" : "retry"}">
    <summary><i>${a.passed ? icon("check") : "!"}</i><span>${phase(a.step)}${a.passed ? "" : " · Retry"}</span>
      <time>${date(a.date)}</time></summary>
    <p>${esc(a.question)}</p></details><p class="feedback">${esc(a.evidence)}</p>`).join("");
}

function detail() {
  const i = selection;
  if (i < 0) {
    return `<div class="meta">${icon("layers")}Lesson ${lesson.id}<span class="pill">${status(lesson)}</span></div>
      <h2>${esc(lesson.goal)}</h2>${progress()}
      <section>${practice()}</section>
      <section><h3>Evidence <b>${lesson.attempts.length}</b></h3>${evidence(lesson.attempts)}</section>`;
  }
  const name = currentName(lesson,i), stage = i % 3, suggestion = i > 2;
  const attempts = lesson.attempts.filter(a => a.step === stage);
  const last = !suggestion && attempts.findLast(a => a.passed);
  const related = lesson.concepts[stage][1];
  const kind = suggestion ? "idea" : state(lesson,i);
  const linked = [];
  for (const item of data.lessons) {
    if (item === lesson || !lesson.named || !item.named) continue;
    const idx = entries(item).findIndex(s => s?.toLowerCase() === name.toLowerCase());
    if (idx >= 0) linked.push([item,idx - 1]);
  }
  const branch = suggestion ? `<h3>Builds on</h3>${jump(lesson,stage)}` :
    related ? `<h3>Explore next</h3>${jump(lesson,i+3)}` : "";
  return `<button class="back" data-index="-1" data-lesson="${lesson.id}">${icon("back")}Lesson ${lesson.id}</button>
    <h2>${esc(name)}</h2><div class="meta ${kind}">${labels[kind]}${last ? " on " + date(last.date) : ""}</div>
    ${suggestion ? `<section>${branch}</section>` :
      `<section><h3>Evidence</h3>${evidence(attempts)}</section>${branch ? `<section>${branch}</section>` : ""}`}
    ${linked.length ? `<section><h3>Connected lessons</h3>${linked.map(([l,n]) => jump(l,n,l.goal)).join("")}</section>` : ""}
    <section>${suggestion ? `<h3>Practice this topic</h3>${commands(name)}` : practice()}</section>`;
}

function jump(item, i, title = currentName(item,i)) {
  return `<button class="jump" data-lesson="${item.id}" data-index="${i}">${esc(title)}${icon("arrow")}</button>`;
}

function today() {
  const byId = new Map(data.lessons.map(l => [l.id, l]));
  const ready = data.ready.map(id => byId.get(id));
  const due = ready.filter(l => l.due).length;
  const current = ready.find(l => l.id === chosen) || ready[0];
  const upcoming = data.next_due ? `Next scheduled review · ${date(data.next_due)}` : "";
  $("activity").innerHTML = `<div class="daily">
    <div class="meta">${icon("book")}${date(data.today)}</div>
    <h1>${current ? "Today’s practice" : "You’re caught up"}</h1>
    ${current ? `<article class="question">
      <div class="meta">Lesson ${current.id} <span class="pill">${phase(current.step)}</span></div>
      <p>${esc(current.question)}</p>
      ${commands("resume " + current.id)}
    </article>
    <p>Try answering from memory. Open the map for hints or past feedback.</p>` :
    `<p>${upcoming || "You’ve finished all scheduled reviews. Start a new topic with your assistant."}</p>`}
  </div>`;
  $("detail").hidden = !current;
  $("detail").innerHTML = `<h2>Practice queue</h2>
    <p>${due} ${due === 1 ? "review" : "reviews"} due · ${ready.length - due} in progress</p>
    <ol class="queue">${ready.map((l,i) => `<li><button data-practice="${l.id}" aria-pressed="${current === l}">
      <span>${i+1}</span>Lesson ${l.id}<small>${l.due ? "Due " + date(l.due) : phase(l.step)}</small>
    </button></li>`).join("")}</ol>
    <small>${upcoming}</small>`;
  if (current) lesson = current;
}

function lab() {
  const record = data.lab;
  const start = `<p>Open the interactive lab in a terminal in your Atlas folder.</p>
    <button class="launch" data-command="python3 -B dashboard.py --lab">${icon("copy")}python3 -B dashboard.py --lab</button>`;
  if (!record) {
    $("detail").hidden = true;
    $("activity").innerHTML = `<div class="daily"><h1>Message delivery lab</h1>
      <p>Predict how many writes survive a lost acknowledgement. Run two local queues and compare the receipts.</p>${start}</div>`;
    return;
  }
  lesson = data.lessons.find(l => l.id === record.id);
  const {batch, checks} = record;
  const selected = checks.find(c => c.turn === traceTurn) || (!batch && checks.at(-1));
  const count = selected ? selected.batch : batch;
  const intro = `<div class="meta">${icon("terminal")}Message delivery lab</div>
    <h1>${selected ? "Execution trace" : "How many writes commit?"}</h1>
    <div class="pipeline">
      <div><small>Initial queue</small><div class="messages">${Array.from({length:count}, (_,i) => `<b>M${i+1}</b>`).join("")}</div></div>
      ${icon("arrow")}<div>${icon("terminal")}Worker</div>${icon("arrow")}<div>${icon("database")}Table</div>
    </div>`;
  const pending = batch ? (selected ? `<button id="again" class="run">Try ${batch} messages ${icon("arrow")}</button>` :
    "<p>Submit both predictions together. Atlas runs the worker against two separate in-memory SQLite tables and saves the results locally.</p>") : practice();
  $("detail").innerHTML = `<div class="meta">${icon("layers")}Lesson ${record.id}<span class="pill">${status(lesson)}</span></div>
    <h2>${batch ? (selected ? "Try another batch" : "Check your prediction") : "Continue the lesson"}</h2>
    ${pending}
    <section><h3>Saved runs <b>${checks.length}</b></h3>
    ${checks.slice().reverse().map(c => `<button class="saved meta ${c.passed ? "pass" : "retry"}" data-trace="${esc(c.turn)}" aria-pressed="${selected?.turn === c.turn}">
      Turn ${esc(c.turn)} · ${esc(c.batch)} messages <small>${c.passed ? "Matched" : "Retry"}</small></button>`).join("") ||
      "<p>Your first pair of traces will appear here.</p>"}</section>`;
  const prompt = `<p>Each run starts with an empty table. The worker takes messages in order, commits one row per delivery, then sends an acknowledgement (ACK). A missing ACK puts the message at the back of the queue.</p>
    ${data.interactive ? `<form id="predict" data-turn="${lesson.turn}">
      <div class="pair">${["Every ACK arrives.", "Only the first ACK for M1 is lost."].map((condition,i) =>
        `<label><strong>Run ${"AB"[i]}</strong>${condition}<span>
          <input required type="number" id="count${i}" min="0" max="99" inputmode="numeric" placeholder="?" aria-label="Run ${"AB"[i]} predicted writes"> writes</span></label>`).join("")}</div>
      <button class="run">Run both cases ${icon("arrow")}</button>
      <p id="labError" role="alert"></p></form>` : start}`;
  $("activity").innerHTML = `<div class="experiment">${intro}${selected ? '<div id="trace"></div>' : prompt}</div>`;
  if (selected) replay(selected);
  if ($("predict")) $("predict").onsubmit = submitPrediction;
}

function replay(check) {
  const total = check.runs[1].events.length;
  $("trace").innerHTML = `<div class="playback">
    <button id="restart">Replay</button>
    <span role="status" id="position"></span>
    <button id="step">Step ${icon("arrow")}</button></div>
    <div class="pair">${check.runs.map((r,i) => `<article>
      <strong>Run ${"AB"[i]}</strong>
      <p class="recall ${r.actual === r.predicted ? "pass" : "retry"}">Predicted ${esc(r.predicted)} · Observed ${esc(r.actual)}</p>
      <small id="queue${i}" aria-live="polite"></small>
      <ol>${r.events.map(e => `<li><b>M${esc(e.message)}</b>Write ${esc(e.writes)}<small class="${e.ack ? "pass" : "retry"}">${e.ack ? "ACK" : "Lost · requeue"}</small></li>`).join("")}</ol>
    </article>`).join("")}</div>`;
  let position = total;
  function show() {
    $("position").textContent = `Delivery ${position} of ${total}`;
    $("step").disabled = position === total;
    check.runs.forEach((run,i) => {
      const event = run.events[Math.min(position, run.events.length) - 1];
      const queue = event ? event.queue : Array.from({length:check.batch}, (_,n) => n+1);
      $("queue" + i).textContent = queue.length ? "Queue · " + queue.map(n => "M"+n).join(" → ") : "Queue empty";
    });
    for (const list of $("trace").querySelectorAll("ol")) {
      Array.from(list.children).forEach((row,i) => row.hidden = i >= position);
    }
  }
  $("restart").onclick = () => { position = 0; show(); $("step").focus(); };
  $("step").onclick = () => { position++; show(); };
  show();
}

async function submitPrediction(event) {
  event.preventDefault();
  const form = event.target, turn = +form.dataset.turn;
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    const response = await fetch("/predict", {method:"POST",
      headers: {Authorization:"Bearer " + accessKey, "Content-Type":"application/json"},
      body: JSON.stringify({turn, a:$("count0").valueAsNumber, b:$("count1").valueAsNumber})});
    if (!response.ok && response.status !== 409) throw Error();
    if (response.status === 409) notify("This turn changed. Your counts were skipped.");
    traceTurn = turn;
    await sync();
    if (view === "Lab" && $("trace")) $("activity").focus();
  } catch {
    form.querySelector("#labError").textContent = "Couldn’t confirm the result. Check the local server and reload before retrying.";
    button.disabled = false;
  }
}

function timeline() {
  const events = data.lessons.flatMap(l => l.attempts.map(a => ({...a,lesson:l})))
    .sort((a,b) => b.turn - a.turn);
  const end = new Date(data.today + "T12:00:00");
  const months = Array.from({length:6}, (_, i) => {
    const d = new Date(end.getFullYear(), end.getMonth() - 5 + i, 1);
    const key = d.getFullYear() + "-" + String(d.getMonth()+1).padStart(2, "0");
    const shown = events.filter(a => a.date.slice(0,7) <= key && a.lesson.named && a.passed && a.step < 3);
    const total = new Set(shown.map(a => currentName(a.lesson,a.step).toLowerCase())).size;
    return {name:d.toLocaleString("en-GB",{month:"short"}), total};
  });
  const max = Math.max(1,...months.map(m => m.total));
  const graph = months.map(m => `<div><span>${m.total || ""}</span><meter min="0" max="${max}" value="${m.total}" aria-label="${m.name}, ${m.total} concepts demonstrated"></meter>${m.name}</div>`);
  const transferred = data.lessons.filter(l => l.step >= stages.length);
  const reviews = transferred.map(latestReview).filter(Boolean);
  const passed = reviews.filter(a => a.passed).length;
  $("activity").innerHTML = `<h1>Activity</h1>
    <h3>Recall after transfer <b>${transferred.length}</b></h3>
    <div class="outcomes">${[[passed, "Passed", "pass"], [reviews.length - passed, "Retry", "retry"],
      [transferred.length - reviews.length, "Awaiting review", "later"]].map(([n,label,tone]) =>
      `<div class="${tone}"><strong>${n}</strong>${label}</div>`).join("")}</div>
    <small>Each lesson counts once by its latest review. Lessons waiting for a first review are shown separately.</small>
    <h3>Concepts demonstrated</h3>
    <div class="chart">${graph.join("")}</div>
    <small>Cumulative total over six months. Each concept counts once, on its first pass.</small>
    <h3>Practice history</h3>
    <div id="events">${events.map(a => `<article>
    ${jump(a.lesson,a.step < 3 ? a.step : -1, a.step < 3 ? currentName(a.lesson,a.step) : a.lesson.goal)}
    ${evidence([a])}</article>`).join("") || "<p>Your first answer will appear here.</p>"}</div>`;
}

function render() {
  if (!data) return;
  for (const name of views) $("show" + name).setAttribute("aria-pressed", view === name);
  $("workspace").hidden = view !== "Map" || !lesson;
  $("activity").hidden = !$("workspace").hidden;
  $("detail").hidden = !lesson;
  if (view === "Lab") return lab();
  if (!lesson) {
    $("activity").innerHTML = `<h1>Start your map</h1><p>Try the train booking exercise in either assistant to add your first lesson.</p>${commands("demo")}`;
    return;
  }
  if (view === "Today") return today();
  if (view === "Activity") timeline();
  else drawMap();
  $("detail").innerHTML = detail();
  $("detail").scrollTop = 0;
}

function search() {
  const term = $("query").value.trim().toLowerCase();
  if (onlyLessons) {
    const matches = data.lessons.filter(item => entries(item).some(s => s?.toLowerCase().includes(term)));
    $("results").innerHTML = matches.map(item => `<article>
      <button data-lesson="${item.id}" data-index="-1">${esc(item.goal)}<small>${status(item)}</small></button>
      ${item.concepts.map(([name],i) => `<button data-lesson="${item.id}" data-index="${i}" class="meta ${state(item,i)}">
        <span>${esc(name)}</span><small>${labels[state(item,i)]}</small></button>`).join("")}</article>`).join("") || "<p>No matches</p>";
    return;
  }
  const matches = data.lessons.flatMap(item => entries(item).flatMap((name, i) => {
    if (!name || !name.toLowerCase().includes(term)) return [];
    return `<button data-lesson="${item.id}" data-index="${i-1}">
      <span>${esc(name)}<small>${i ? esc(item.goal) : "Lesson " + item.id}</small></span>
      <small>${!i ? status(item) : i > 3 ? labels.idea : labels[state(item,i-1)]}</small></button>`;
  }));
  $("results").innerHTML = matches.join("") || "<p>No matches</p>";
}
function picker(lessons) {
  if (!data) return;
  onlyLessons = lessons;
  $("query").placeholder = lessons ? "All lessons · filter by topic" : "Find a concept or lesson";
  $("query").value = "";
  search();
  $("picker").showModal();
  $("query").focus();
}

document.addEventListener("click", async event => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.dataset.trace || button.id === "again") {
    traceTurn = +button.dataset.trace || undefined;
    lab();
    $("activity").focus();
    $("activity").scrollTop = 0;
  }
  if (button.dataset.practice) {
    chosen = +button.dataset.practice;
    today();
    $("activity").focus();
    $("activity").scrollTop = 0;
  }
  if (button.dataset.lesson) {
    $("picker").close();
    select(data.lessons.find(l => l.id === +button.dataset.lesson), +button.dataset.index);
    $("detail").focus({preventScroll:true});
  }
  if (button.dataset.command) {
    const command = button.dataset.command;
    try {
      await navigator.clipboard.writeText(command);
      notify("Copied  " + command);
    } catch {
      window.prompt("Copy this command", command);
    }
  }
});
let noticeTimeout;
function notify(message) {
  $("notice").textContent = message;
  clearTimeout(noticeTimeout);
  noticeTimeout = setTimeout(() => $("notice").textContent = "", 3500);
}
$("find").onclick = () => picker(false);
$("lessons").onclick = () => picker(true);
$("query").oninput = search;
$("query").onkeydown = event => {
  if (event.key === "Enter") $("results").querySelector("button")?.click();
};
$("close").onclick = () => $("picker").close();
document.onkeydown = event => {
  if (event.key === "/" && !$("picker").open && data) {
    event.preventDefault();
    picker(false);
  }
};
for (const name of views) {
  $("show" + name).onclick = () => {
    view = name;
    chosen = undefined;
    selection = -1;
    render();
    $("activity").scrollTop = $("detail").scrollTop = 0;
    if (view === "Map") fit();
  };
}

function transform() {
  const view = $("viewport");
  if (!view.clientWidth) return;
  if (lesson && $("scene").classList.contains("narrow") !== narrow()) drawMap();
  const base = Math.min(view.clientWidth/$("scene").offsetWidth,view.clientHeight/$("scene").offsetHeight,1.35);
  $("scene").style.transform = `translate(${panX}px,${panY}px) scale(${base*scale})`;
  $("zoom").textContent = Math.round(scale * 100) + "%";
  $("smaller").disabled = scale <= 0.6;
  $("larger").disabled = scale >= 2.4;
}
function fit() {
  scale = 1;
  panX = panY = 0;
  transform();
}
$("larger").onclick = () => { scale = Math.min(scale + 0.2, 2.4); transform(); };
$("smaller").onclick = () => { scale = Math.max(scale - 0.2, 0.6); transform(); };
$("reset").onclick = fit;
new ResizeObserver(transform).observe($("viewport"));
$("viewport").onpointerdown = event => {
  if (event.target.closest("button") || event.button !== 0) return;
  const view = $("viewport");
  const x = event.clientX - panX, y = event.clientY - panY;
  view.setPointerCapture(event.pointerId);
  view.onpointermove = move => { panX = move.clientX - x; panY = move.clientY - y; transform(); };
  view.onlostpointercapture = () => view.onpointermove = null;
};

const accessKey = location.hash.slice(1) || history.state;
history.replaceState(accessKey, "", "/");
let loading = false;
async function sync() {
  if (loading || document.hidden) return;
  loading = true;
  try {
    const response = await fetch("/progress", {headers: {Authorization:"Bearer " + accessKey}});
    if (response.status === 403) {
      $("sync").textContent = "Access denied";
      $("activity").hidden = false;
      $("workspace").hidden = $("detail").hidden = true;
      $("activity").textContent = "Open the full private link printed by dashboard.py in your terminal.";
      return;
    }
    if (!response.ok) throw Error();
    const update = await response.json();
    if (JSON.stringify(data) !== JSON.stringify(update)) {
      if (!data && update.interactive) view = "Lab";
      else if (!data && update.lessons.some(l => l.due && l.question)) view = "Today";
      data = update;
      lesson = data.lessons.find(l => l.id === lesson?.id) || data.lessons[0];
      if (!lesson) selection = -1;
      render();
      if ($("picker").open) search();
    }
    $("sync").textContent = "Local · Live";
    $("sync").className = "live";
  } catch {
    $("sync").textContent = "Offline · Retrying";
    $("sync").className = "retry";
  } finally {
    loading = false;
  }
}
sync();
document.addEventListener("visibilitychange", sync);
setInterval(sync, 5000);
