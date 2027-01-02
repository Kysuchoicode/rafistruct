// The page: what each command does. It shows what engine.py answers and calculates no results itself.
// The commands, menus, Ribbon and icons come from interface.json, made from the desktop program by tools/web_interface.py.
import { Commands, Ribbon, check, choice, closePopup, closeWindow, el, group, menuBar, number, question, radio, read, row, showTree, showWindow, windowOf } from "./ui.js";
import { memberWindow, outdated, summaryWindow } from "./design.js";
import { DRAW_MODES, SNAPS } from "./drawing.js";
import { editTables } from "./edit_tables.js";
import { definitionList, help, openForm } from "./forms.js";
import { Properties, addTips, keep, kept, namedViews, unitsMenu } from "./options.js";
import { View, short } from "./view.js";

const $ = (id) => document.getElementById(id);
const worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
const waiting = new Map();
let calls = 0;

const ask = (call, ...args) => askWith(null, call, ...args);

// needs: "xlsx", "docx" or "pdf", the libraries for such a file are loaded first
function askWith(needs, call, ...args) {
  return new Promise((resolve, reject) => {
    waiting.set(++calls, { resolve, reject });
    worker.postMessage({ id: calls, call, args, needs });
  });
}

const face = await (await fetch(new URL("interface.json", import.meta.url))).json();
const NAME = "RafiStruct Web";
const DESKTOP = "Only in the desktop program", NO_MODEL = "Open a model first", NO_RESULTS = "Run the analysis first";

let ready = false, busy = false;
let model = null;                           // the last answer of engine.py about the whole model
let selection = [], before = [];            // [kind, name]; before: the earlier selections
const results = () => Boolean(model?.cases.length);

worker.onmessage = ({ data }) => {
  if (data.progress) return progress(`${data.progress}…`);
  if (data.failed) return progress(`RafiStruct could not start: ${data.failed}`, true);
  if (data.ready) {
    ready = true;
    for (const e of [document, $("about").content]) e.querySelectorAll(".version").forEach((v) => { v.textContent = data.ready; });
    progress("Ready. The first step is a model:");
    Promise.all([ask("preferences", kept("preferences")).then(takeLooks), setPage(kept("page"))]).catch((error) => status(error.message, true));
    return status("Ready");
  }
  const { resolve, reject } = waiting.get(data.id);
  waiting.delete(data.id);
  if (data.error === undefined) resolve(data.value);
  else reject(new Error(data.error));
};
worker.onerror = (event) => progress(`RafiStruct could not start: ${event.message || "this browser cannot run it"}`, true);

function progress(text, bad = false) {
  $("progress").textContent = text;
  status(text, bad);
  refresh();
}

function status(text, bad = false) {
  $("status").textContent = $("status").title = text;
  $("status").classList.toggle("bad", bad);
}

// One task at a time: the commands that need Python are off until it ends
async function task(text, work) {
  if (busy) return;
  busy = true;
  document.body.classList.add("busy");
  status(text);
  refresh();
  const start = Date.now(), clock = setInterval(() => { if (Date.now() - start > 2500 && $("status").textContent.startsWith(text)) status(`${text} ${Math.round((Date.now() - start) / 1000)} s`); }, 1000);
  try {
    await work();
    if ($("status").textContent.startsWith(text)) status("");
  } catch (error) {
    status(error.message, true);
  }
  clearInterval(clock);
  busy = false;
  document.body.classList.remove("busy");
  refresh();
}

function say(title, text) {
  showWindow(title, el("p", {}, text), [["OK", null, true]], { modal: true });
}

// --- views
const frames = [...document.querySelectorAll("#views .view")];
const events = {
  activated: activate, clicked: toggle, info, hover,
  boxed: (objects) => select([...selection, ...objects]),
  drawn: (view) => { titles(view); follow(view); if (bounding && view.view !== "3D") planesChanged(); },
  modeEnded: () => setMode("select"),
  draw, say: (text) => status(text), crossings: (names) => ask("crossing_points", JSON.stringify(names)), planes, measure,
};
const snaps = new Set(["points", "middles", "crossings"]);
let bounding = false;                       // Show Bounding Plane
let views = [];
try {
  views = frames.map((f) => new View(f.querySelector(".canvas"), face, events, snaps));
  views[1].setView("XY");
} catch {
  frames[0].querySelector(".title").textContent = "No views: this browser has no WebGL. The analysis and the tables work.";
}
let active = views[0], mode = "select", two = true;
const narrow = matchMedia("(max-width: 760px)");
const shown = () => views.filter((v, k) => k === 0 || (two && !narrow.matches));

// Show Bounding Plane: [axis, coordinate] of the plans and elevations that are open
function planes() {
  return bounding ? shown().filter((v) => v.axis !== null && v.model).map((v) => [v.axis, v.levels[v.level][0]]) : [];
}
const planesChanged = () => { for (const v of views) if (v.view === "3D" && v.model) v.redraw(); };

// Measure: a click was added to the points
async function measure(view, points) {
  const text = await ask("measure", JSON.stringify(points));
  if (view.pen.points !== points || !text.length) return;
  view.measured = text;
  view.render();
  status(text[0]);
}

function activate(view) {
  if (active === view) return;
  active = view;
  refresh();
}

function setMode(name) {
  if (mode === "measure" && name !== mode) status("");
  mode = name;
  for (const v of views) v.setMode(name);
  $("views").dataset.mode = DRAW_MODES.includes(name) ? "draw" : name;
  showTool();
  refresh();
}

function showTwo(on) {
  two = on;
  if (active === views[1] && !on) active = views[0];
  arrange();
  refresh();
}

function arrange() {
  frames[1].hidden = shown().length < 2;
  if (bounding) planesChanged();
  for (const v of shown()) if (v.late) { v.late = false; show(v, v.display ?? null); }
}
narrow.onchange = arrange;

const PLACE = { XY: ["Plan", "Z"], XZ: ["Elevation", "Y"], YZ: ["Elevation", "X"] };

// As ModelView.title_text of the desktop program
function titleOf(view) {
  let text = "3D View";
  if (view.view !== "3D") {
    const [value, label] = view.levels[Math.min(view.level, view.levels.length - 1)], [name, axis] = PLACE[view.view];
    text = `${name} ${view.view}  ${axis} = ${Number(value.toPrecision(6))}  (axis ${label})`;
  }
  const { kind, data } = view.result ?? {};
  if (kind === "design") text += `   |   Design ratios: ${data.title}`;
  else if (kind) {
    const c = view.display.case, what = view.display.type === "stress" ? "stresses" : "forces", k = model.modes.indexOf(c), unit = data.unit ? `, ${data.unit}` : "";
    text += `   |   ${{ deformed: "Deformed shape", diagram: `Frame ${what}`, contour: `Shell ${what}`, loads: "Loads", reactions: "Reactions" }[kind]}: ${c}`;
    if (k >= 0) text += `, T = ${Number(model.periods[k].toPrecision(4))} s`;
    if (kind === "loads" || kind === "reactions") text += data.title && `  (${data.title})`;
    else text += kind === "deformed" ? `  (scale x${Number(view.result.scale.toPrecision(3))})` : `  (${data.title}${unit})`;
  }
  return view.hidden.size || view.limits ? `${text}   |   Part of the model` : text;
}

function titles(view) {
  const place = frames[views.indexOf(view)];
  if (!place || !view.look) return;         // no looks: Python has not started
  const [title, legend, notes] = [".title", ".legend", ".notes"].map((c) => place.querySelector(c)), { data, range, colors } = view.result ?? {};
  const { ground, colors: ink, title: size } = view.look;
  place.style.background = `linear-gradient(to top, ${ground[0]}, ${ground[1]})`;
  for (const [name, value] of [["--ink", ink.title], ["--note", ink.notes], ["--loads", ink.loadLabels], ["--size", size]]) place.style.setProperty(name, value);
  title.textContent = model ? titleOf(view) : "";
  notes.textContent = [data?.self_weight, ...(data?.notes ?? [])].filter(Boolean).join("\n");
  if (data?.note) title.append(el("small", {}, data.note));
  legend.hidden = !range && !data?.legend;
  legend.classList.toggle("bands", Boolean(data?.legend));
  if (data?.legend) legend.replaceChildren(el("b", {}, RATIO), ...data.legend.map(([color, label]) => { const box = el("i"); box.style.background = color; return el("div", {}, box, label); }));
  if (!range) return;
  const n = colors.length, bar = el("div", { className: "bar" });
  bar.style.background = `linear-gradient(to top, ${colors.map((c, k) => `rgb(${c}) ${(100 * k) / n}% ${(100 * (k + 1)) / n}%`).join(", ")})`;
  legend.replaceChildren(el("b", {}, view.result.kind === "loads" ? data.unit : data.short ?? data.title), bar,
    el("div", { className: "ticks" }, [1, 0.75, 0.5, 0.25, 0].map((t) => el("span", {}, short(range[0] + t * (range[1] - range[0]))))));
}

const RATIO = "Utilisation ratio";

// The legend for a picture of a view
function legendOf({ result }) {
  const { data, range, colors, kind } = result ?? {};
  if (data?.legend) return { title: RATIO, rows: data.legend };
  if (!range) return null;
  const steps = colors.length > 20 ? 20 : colors.length, mark = Math.max(1, Math.round(steps / 5));
  return { title: kind === "loads" ? data.unit : data.short ?? data.title, whole: true, rows: Array.from({ length: steps }, (_, k) => {
    const at = 1 - (k + 0.5) / steps, edge = k === steps - 1 ? 0 : 1 - k / steps;
    return [`rgb(${colors[Math.min(colors.length - 1, Math.floor(at * colors.length))]})`, k % mark === 0 || k === steps - 1 ? short(range[0] + edge * (range[1] - range[0])) : ""];
  }) };
}

// --- the model and what stands around the views
const count = (n, text) => `${n} ${text}${n === 1 ? "" : "s"}`;

function take(answer) {
  model = { ...model, ...answer };
  showName();
  for (const [key, names] of [["frame", model.geometry?.sections], ["shell", model.geometry?.shell_sections], ["link", model.geometry?.link_properties]]) if (names && !names.includes(tool[key])) tool[key] = names[0] ?? "";
  if (DRAW_MODES.includes(mode)) showTool();
  $("state").textContent = `${count(model.nodes, "node")}, ${count(model.frames, "frame")}, ${count(model.shells, "shell")}  |  ${results() ? "Analysed" : "Not analysed"}`
    + `${model.locked ? ", locked" : ""}`;
  $("units").textContent = model.units;
  showTree($("tree").lastElementChild, model.tree, openEntry);
  const list = $("messages").querySelector("ul");
  list.replaceChildren(...model.messages.map((m) => el("li", { className: m.kind }, m.objects.length ? el("button", { onclick: () => pick(m.objects) }, m.text) : m.text)));
  if (!model.messages.length) list.append(el("li", {}, "No messages"));
  if (windowOf(TABLES)) showTables();
  showProperties();
}

// The colours and sizes of Options > Preferences, Dimensions/Tolerances and Set Colors
function takeLooks(answer) {
  face.looks = answer.looks;
  face.gray = answer.gray;
  document.body.classList.toggle("dark", answer.dark);
  if (!model) return;
  take(answer);
  for (const v of views) v.setModel(model.geometry, true);
}

async function keptLooks({ answer }) {
  keep("preferences", answer.prefs);
  if (answer.by_objects !== undefined) for (const v of views) {
    if (answer.by_objects) v.options.color_by = "objects";
    else if (v.options.color_by === "objects") v.options.color_by = "sections";
  }
  takeLooks(answer);
  await task("Drawing…", again);
  refresh();
}

function showName() {
  $("name").textContent = document.title = `${model.dirty ? "*" : ""}${model.name} - ${NAME}`;
}

const closeResults = () => ["Display Deformed Shape", "Display Frame Forces/Stresses", "Display Shell Forces/Stresses"].forEach(closeWindow);

function opened(name, answer) {
  closeResults();
  model = null;
  setMode("select");
  [selection, before] = [[], []];
  $("start").hidden = true;
  take(answer);
  $("messages").hidden = !model.messages.length;
  for (const v of views) {
    v.display = null;
    v.setSelection([]);
    v.setModel(model.geometry);
  }
  info(null);
  status(`${name} is open. Analyze > Run Analysis (F5) calculates it.`);
  refresh();
}

// Before another model takes the place of a changed one. false: the user wants to keep it
async function discard() {
  if (!model?.dirty) return true;
  const answer = await question(NAME, "The model has changed. Save it?", [["Save", "save", true], ["Don't Save", "no"], ["Cancel", null]]);
  if (answer === "save") await save();
  return Boolean(answer);
}
addEventListener("beforeunload", (e) => { if (model?.dirty) e.preventDefault(); });

const readFile = async (file) => await discard() && task("Opening…", async () => opened(file.name, await ask("open_model", await file.text())));
const openFile = () => $("file").click();
// also exchange files, which the desktop program has in File > Import
const given = (file) => (/\.[s$]2k$/i.test(file.name) ? readS2k : /\.dxf$/i.test(file.name) ? readDxf : readFile)(file);
$("file").onchange = () => {
  const [file] = $("file").files;
  if (file) given(file);
  $("file").value = "";                    // so that the same file can be opened again
};
addEventListener("dragover", (e) => e.preventDefault());
addEventListener("drop", (e) => {
  e.preventDefault();
  const [file] = e.dataTransfer.files;
  if (file && ready) given(file);
});

const samples = [...$("samples").children].map((b) => {
  b.onclick = () => openSample(b.dataset.sample, b.textContent);
  return { text: b.textContent, run: b.onclick };
});

async function openSample(file, title) {
  if (!ready) return status("Python is still loading");
  if (!(await discard())) return undefined;
  return task("Opening…", async () => {
    const answer = await fetch(new URL(`samples/${file}`, import.meta.url));
    if (!answer.ok) throw new Error(`${title}: ${answer.status} ${answer.statusText}`);
    opened(title, await ask("open_model", await answer.text()));
  });
}

function download(blob, name) {
  const link = el("a", { href: URL.createObjectURL(blob), download: name.replace(/[\\/:*?"<>|]+/g, "_") });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  status(`${link.download} was given to the browser to save`);
}

const save = () => task("Saving…", async () => {
  download(new Blob([await ask("model_file")], { type: "application/json" }), `${model.name}.scm`);
  model.dirty = false;
  showName();
});
const pictureOf = (view) => view.picture(titleOf(view), { legend: legendOf(view) });
const picture = () => pictureOf(active).toBlob((blob) => download(blob, `${model.name}.png`));

async function copyPicture() {
  const canvas = pictureOf(active);
  try {
    // the promise inside: Safari copies only in the same moment as the click
    await navigator.clipboard.write([new ClipboardItem({ "image/png": new Promise((done) => { canvas.toBlob(done); }) })]);
    status(`Copied the view (${canvas.width} x ${canvas.height} pixels)`);
  } catch {
    status("This browser does not let the page copy a picture. Use File > Save View as Picture", true);
  }
}

// --- changes of the model, one after the other. The results belong to the model of before, so a locked model asks first.
// The loads are not results: a view that shows them goes on, if their case is still there
const LOADS = { kind: "loads", type: "all", direction: null, face: null, contours: false, values: true, corners: false, joint_loads: true };
function withoutResults() {
  closeResults();
  outdated(closeWindow);
  for (const v of views) if (v.display?.kind !== "loads" || !model.load_cases.includes(v.display.case)) v.display = null;
}
const again = async () => { for (const v of views) await show(v, v.display).catch((error) => { v.display = null; status(error.message, true); }); };

async function permit() {
  if (!model.locked) return true;
  if (!(await question(NAME, "The model is locked because it has been analysed. Unlock it to make this change? The analysis results are deleted.", [["Yes", true, true], ["No", false]]))) {
    status("The model is locked and was not changed");
    return false;
  }
  take(await ask("unlock"));
  withoutResults();
  await again();
  refresh();
  return true;
}

function changed(answer) {
  const { metre, units, declared } = model;
  take(answer);
  withoutResults();
  // after an assignment of loads the view shows them all
  if (answer.shown && active) active.display = { ...LOADS, case: answer.shown };
  const exists = (o) => pointsOf(o).length;
  before = before.map((b) => b.filter(exists)).filter((b) => b.length);
  selection = answer.selection;
  if (!model.messages.length) $("messages").hidden = true;
  for (const v of views) {
    v.hidden = new Set(hiddenIn(v).filter(exists).map((o) => o.join(" ")));
    v.selection = new Set(selection.map((o) => o.join(" ")));
    v.setModel(model.geometry, true);
  }
  // other units, also after Undo: every coordinate has changed
  if (declared && model.declared && units !== model.units) {
    const factor = model.metre / metre;
    for (const key of ["size", "x", "y", "z", "spacing"]) if (Number(tool[key])) tool[key] = String(Number((tool[key] * factor).toPrecision(12)));
    for (const v of views) v.converted(factor);
    showTool();
  }
  info(null);
  status(answer.said ? `${answer.said}.` : "");
  refresh();
  if (answer.warning) say(NAME, answer.warning);
  return again();
}

let line = Promise.resolve();
// what: a name of CHANGES in engine.py, or "undo", "redo". Clicks can come faster than the changes are made
function change(what, values = null) {
  line = line.then(async () => {
    if (!model || !(await permit())) return;
    while (busy) await new Promise((done) => { setTimeout(done, 20); });
    await task("Changing the model…", async () => {
      const chosen = JSON.stringify(selection), answer = await (values ? ask("change", what, JSON.stringify(values), chosen) : ask(what, chosen));
      if (answer.error) throw new Error(`${answer.error}. The model was not changed.`);
      await changed(answer);
    });
  }).catch((error) => status(error.message, true));
  return line;
}

// --- windows that ask for data
async function form(name, args = {}, then = null, done = changed) {
  return openForm({ ask, name, args, selection: () => selection, permit: name === "new" ? null : permit, done: (answer) => { done(answer); then?.(); } });
}
const formOf = (name, args) => () => form(name, args).catch((error) => say(NAME, `${error.message}.`));

// Windows that leave the model as it is: a locked one stays locked
const setting = (name, done = keptSettings, args = {}) => () => openForm({ ask, name, args, selection: () => selection, done }).catch((error) => say(NAME, `${error.message}.`));

function keptSettings(answer) {
  take(answer);
  if (!model.design) withoutChecks();
  status("");
  refresh();
}

const newModel = async () => await discard() && form("new", {}, null, (answer) => opened("The new model", answer));

const define = (kind) => () => definitionList({ ask, kind, open: form,
  remove: async (kind, name) => {
    if (!(await permit())) return "";
    const answer = await ask("delete_definition", kind, name, JSON.stringify(selection));
    if (!answer.error) changed(answer);
    return answer.error ?? "";
  } });

// --- units of the model
async function changeUnits(units) {
  let answer = null;
  await task("Changing the units…", async () => {
    answer = await ask("change_units", JSON.stringify(units), JSON.stringify(selection));
    await changed(answer);
  });
  if (answer?.again) {
    await run();
    if (results()) status(`${answer.said}.`);
  }
}
const showUnits = () => (model ? unitsMenu({ ask, commands, button: $("units"), change: changeUnits, declare: () => form("declare_units") }).catch((error) => status(error.message, true)) : undefined);
const savedViews = () => namedViews({ ask, title: NAME, view: () => active, changed: () => { model.dirty = true; showName(); }, shown: (view) => { refresh(); axes(); arrange(); return show(view, view.display); } })
  .catch((error) => say(NAME, error.message));

function limits() {
  const view = active;
  openForm({ ask, name: "view_limits", args: { limits: view.limits }, selection: () => selection,
    done: ({ answer }) => { for (const v of answer.all ? views : [view]) v.setLimits(answer.limits); } }).catch((error) => say(NAME, `${error.message}.`));
}

// --- exchange files
const choose = (accept, then) => () => el("input", { type: "file", accept, onchange: (e) => { if (e.target.files[0]) then(e.target.files[0]); } }).click();
const bytes = async (file) => new Uint8Array(await file.arrayBuffer());

// What was not the same in the other program; more: all names, where the text has only some
function told(title, { report, more }) {
  showWindow(title, [el("p", {}, report), more ? el("details", {}, el("summary", {}, "All names"), el("pre", {}, more)) : null], [["OK", null, true]], { modal: true });
}

const readS2k = async (file) => await discard() && task("Importing…", async () => {
  const answer = await ask("import_s2k", await bytes(file));
  if (answer.error) return say(NAME, `${answer.error}.`);
  opened(file.name, answer);
  return told("Import SAP2000 Text File", answer);
});

async function readDxf(file) {
  if (!model) return status(NO_MODEL);
  const read = {};
  await task("Reading the drawing…", async () => Object.assign(read, await ask("read_dxf", await bytes(file)), { done: true }));
  if (read.error) return say(NAME, `${read.error.replace(/\. ?$/, "")}.`);
  return read.done && form("import_dxf", {}, () => { for (const v of views) v.fit(); }).catch((error) => say(NAME, `${error.message}.`));
}

const exported = (kind) => () => task("Exporting…", async () => {
  const made = await ask(`export_${kind}`);
  if (made.error) return say(NAME, `${made.error}.`);
  download(new Blob([await ask("take_file")]), `${model.name}.${kind}`);
  if (made.layers) status(`${$("status").textContent}, ${count(made.layers, "layer")}, in ${made.unit}`);
  return made.report && told("Export SAP2000 Text File", made);
});

// --- fast editing
const copyThem = (assigns) => () => task("Copying…", async () => {
  const answer = await ask("copy_objects", JSON.stringify(selection), assigns);
  if (answer.error) throw new Error(`${answer.error}.`);
  status(answer.said);
});
const nudge = (right, up) => [() => (active.view === "3D" ? status("Nudge works in a plan or an elevation") : change("nudge", { view: active.view, right, up })), "selection"];
// other objects can have the names of the hidden ones now
const relabelled = (answer) => { for (const v of views) v.hidden = new Set(); return changed(answer); };
const cellEditor = () => editTables({ ask, title: NAME, selection: () => selection, permit, done: changed, analysed: results }).catch((error) => say(NAME, error.message));

// --- drawing. tool: what the next click draws with
const tool = { frame: "", shell: "", link: "", n1: "1", n2: "1", size: "0", x: "0", y: "0", z: "0", by: "number", number: "2", spacing: "0", along: "short", brace: "x", pinned: true };
const TOOLS = {                             // title, fields, what to do
  node: ["Draw Node", ["x", "y", "z"], "Click a point. Nodes that no element uses are deleted when the analysis runs."],
  frame: ["Draw Frame", ["frame"], "Click nodes or grid intersections in turn. Right click, Esc or Finish ends the line."],
  quick_frame: ["Quick Draw Frame", ["frame"], "Click a part of a grid line, or drag a box around several."],
  quick_beam: ["Secondary Beams", ["frame", "by", "number", "spacing", "along", "pinned"], "Click a grid cell in a plan, or drag a box around several."],
  quick_brace: ["Braces", ["frame", "brace", "pinned"], "Click a grid cell in an elevation, or drag a box around several."],
  shell: ["Draw 4-Point Shell", ["shell", "n1", "n2"], "Click the 4 corners in order around it."],
  rect_shell: ["Draw Rectangular Shell", ["shell", "n1", "n2", "size"], "Click two opposite corners."],
  poly_shell: ["Draw Polygon Shell", ["shell", "size"], "Click the corners in order. The first corner, right click or Finish closes it."],
  quick_shell: ["Quick Draw Shell", ["shell", "n1", "n2"], "Click a grid cell in a plan or elevation, or drag a box around several."],
  link1: ["Draw 1-Joint Link", ["link"], "Click the joint that the link connects to the ground."],
  link2: ["Draw 2-Joint Link", ["link"], "Click the two ends."],
  reshape: ["Reshape", [], "Drag a node to its new place."],
  measure: ["Measure", [], "Click points in turn: the distance between the last two, the length of the whole line, the angle and the enclosed area. Right click or Esc starts again."],
};

function showTool() {
  const box = $("drawing"), [title, fields, tip] = TOOLS[mode] ?? [];
  box.hidden = !title || !model;
  if (box.hidden) return;
  const g = model.geometry, same = (names) => names.map((n) => [n, n]);
  const field = (key) => {
    const text = (label) => row(label, el("input", { name: key, value: tool[key], inputMode: "decimal", oninput: (e) => { tool[key] = e.target.value; } }));
    const pick = (label, options) => row(label, Object.assign(choice(key, options, tool[key]), { onchange: (e) => { tool[key] = e.target.value; if (key === "by") showTool(); } }));
    return {
      frame: () => pick("Frame section", same(g.sections)), shell: () => pick("Shell section", same(g.shell_sections)), link: () => pick("Link property", same(g.link_properties)),
      n1: () => text("Divisions along edge 1"), n2: () => text("Divisions along edge 2"), size: () => text(`Largest element (${model.length}), 0 = off`),
      x: () => text(`Offset X (${model.length})`), y: () => text(`Offset Y (${model.length})`), z: () => text(`Offset Z (${model.length})`),
      by: () => pick("Beams per cell by", [["number", "Number of beams"], ["spacing", "Largest spacing"]]),
      number: () => tool.by === "number" && text("Number"), spacing: () => tool.by === "spacing" && text(`Largest spacing (${model.length})`),
      along: () => pick("Beams parallel to", [["short", "Shorter side of the cell"], ["X", "X"], ["Y", "Y"]]),
      brace: () => pick("Brace type", [["x", "X"], ["v", "V"], ["inverted", "Inverted V"]]),
      pinned: () => { const c = check(key, "Pinned at both ends (M2, M3)", tool.pinned); c.firstChild.onchange = (e) => { tool.pinned = e.target.checked; }; return c; },
    }[key]();
  };
  box.querySelector("h2 span").textContent = title;
  box.lastElementChild.replaceChildren(...fields.map(field).filter(Boolean), el("p", { className: "hint" }, tip),
    el("div", { className: "row" }, ["frame", "poly_shell"].includes(mode) ? el("button", { type: "button", onclick: () => active.pen.finish() || active.pen.cancel() }, "Finish") : null,
      el("button", { type: "button", onclick: () => setMode("select") }, "End")));
}

const drawing = (name) => async () => {
  if (!(await permit())) return;
  setMode(name);
  status(`${TOOLS[name][0]}: ${TOOLS[name][2][0].toLowerCase()}${TOOLS[name][2].slice(1)}`);
};

// Measuring changes nothing: a locked model stays locked
function measuring() {
  setMode(mode === "measure" ? "select" : "measure");
  if (mode === "measure") status(`Measure: ${TOOLS.measure[2][0].toLowerCase()}${TOOLS.measure[2].slice(1)}`);
}

// What the mouse has drawn in the active view
function draw(what, data) {
  const value = (key, label, whole = false) => {
    const v = Number(tool[key].trim().replace(",", ".") || NaN);
    if (!Number.isFinite(v) || (whole && !(Number.isInteger(v) && v >= 1 && v <= (key === "number" ? 100 : 50)))) throw new Error(`${label}: '${tool[key]}' is not ${whole ? "a whole number that can be used" : "a number"}`);
    return v;
  };
  const frame = () => { if (!tool.frame) throw new Error("No frame sections defined yet"); return { section: tool.frame }; };
  const shell = () => { if (!tool.shell) throw new Error("No shell sections defined yet"); return { section: tool.shell }; };
  const parts = () => ({ n1: value("n1", "Divisions along edge 1", true), n2: value("n2", "Divisions along edge 2", true) });
  const size = () => ({ size: value("size", "Largest element") }), number = tool.by === "number";
  const calls = {
    node: () => ["node", { at: data, offset: ["x", "y", "z"].map((k) => value(k, `Offset ${k.toUpperCase()}`)) }],
    frame: () => ["frames", { lines: [data], ...frame() }], quick_frame: () => ["frames", { lines: data, ...frame() }],
    shell: () => ["shells", { cells: [data], ...shell(), ...parts() }], quick_shell: () => ["shells", { cells: data, ...shell(), ...parts() }],
    rectangle: () => ["rectangle", { a: data[0], b: data[1], axis: active.axis, ...shell(), ...parts(), ...size() }],
    polygon: () => ["polygon", { points: data, ...shell(), ...size() }],
    quick_beam: () => ["beams", { cells: data, ...frame(), pinned: tool.pinned, along: tool.along, number: number ? value("number", "Number", true) : 0,
      spacing: number ? 0 : value("spacing", "Largest spacing") }],
    quick_brace: () => ["braces", { cells: data, ...frame(), pinned: tool.pinned, kind: tool.brace }],
    link1: () => ["link", { points: data, prop: tool.link }], link2: () => ["link", { points: data, prop: tool.link }],
    reshape: () => ["reshape", { node: data[0], to: data[1] }],
  };
  try {
    return change(...calls[what]());
  } catch (error) {
    return status(error.message, true);
  }
}

const snapTo = Object.fromEntries(Object.keys(SNAPS).map((key) => [`snap:${key}`, [() => {
  if (!snaps.delete(key)) snaps.add(key);
  for (const v of views) v.pen.changed();
  refresh();
}, "view", () => snaps.has(key)]]));

// --- the analysis
const run = () => task("Analysing...", async () => {
  const r = await ask("run");
  take(r);
  for (const v of views) v.setModel(r.geometry, true);
  const gone = selection.filter((o) => !pointsOf(o).length);           // the run deletes nodes without an element
  if (gone.length) select(selection.filter((o) => !gone.includes(o)), false);
  before = [];
  for (const v of views) v.setHidden(hiddenIn(v).filter((o) => pointsOf(o).length));
  if (model.messages.length) $("messages").hidden = false;
  if (r.error !== null) {
    withoutResults();
    await again();
    status(`Analysis failed: ${r.error}`, true);
    return say(NAME, `Analysis failed: ${r.error}`);
  }
  const first = [...r.cases.filter((c) => !c.envelope).map((c) => c.name), ...r.modes][0];
  if (first && (r.frames || r.shells)) {
    for (const v of views) v.display = { ...DEFORMED, case: first };
    for (const v of views) await show(v, v.display);
  }
  const warned = r.messages.filter((m) => m.kind === "warning").length;
  status(`Analysis complete: ${count(r.nodes, "node")} (${6 * r.nodes} degrees of freedom), ${r.cases.length} cases/combinations, ${r.seconds.toFixed(2)} s`
    + `${r.equilibrium === null ? "" : `, reactions equal loads within ${r.equilibrium.toExponential(1)}`}${warned ? `, ${count(warned, "warning")}` : ""}`);
});

function lock() {
  if (!model.locked) {
    setMode("select");
    return task("Locking…", async () => take(await ask("lock")));
  }
  showWindow(NAME, el("p", {}, "The model is locked because it has been analysed. Unlock it? The analysis results are deleted."),
    [["Yes", () => { task("Unlocking…", async () => { take(await ask("unlock")); withoutResults(); await again(); }); }, true], ["No", null]], { modal: true });
  return undefined;
}

// Look for errors again: the model may have changed since it was opened or run
const checkModel = () => task("Checking…", async () => {
  take(await ask("check_model"));
  const n = model.messages.length;
  $("messages").hidden = !n;
  if (n) status(`${count(n, "message")} about the model. Click one to select its elements`);
  else say(NAME, "No obvious errors in the model. Ready to run the analysis.");
});

async function log() {
  await task("Reading…", async () => textWindow("Input/Log Files", [await ask("log", "input"), results() ? await ask("log", "run") : ""].filter(Boolean).join("\n\n")));
}
const lastRun = () => task("Reading…", async () => textWindow("Last Run Details", await ask("log", "run")));
const textWindow = (title, text) => { showWindow(title, el("pre", {}, text), [["Save", () => { download(new Blob([text], { type: "text/plain" }), `${model.name} - ${title}.txt`); return false; }],
  ["Close", null, true]], { resize: true }); };

// --- results in a view. display: {kind, case, component, ...}, what the window of the results has
const DEFORMED = { kind: "deformed", component: "U", scaling: "auto", scale: 1, shadow: true, cubic: true, increments: 0, positive: false, contours: true, continuous: true, range: "auto", low: 0, high: 1 };
const DIAGRAM = { kind: "diagram", type: "force", component: "M3", stress_component: "S11", point: "maxmin", step: "both", scaling: "auto", scale: 1, style: "fill", values: true };
const CONTOUR = { kind: "contour", type: "force", component: "M11", stress_component: "S11", face: "top", step: "max", averaging: "all", groups: [], deformed: false, continuous: false, range: "auto", low: 0, high: 1 };
const componentOf = (display) => (display.type === "stress" ? display.stress_component : display.component);
// The stress of a diagram, for engine.diagram and engine.frame_value; "": a force
const stressOf = ({ type, point, step, case: c }) => (type === "stress" ? JSON.stringify({ point: /^\d+$/.test(point) ? Number(point) : point, step: envelope(c) ? step : "both" }) : "");

async function show(view, display) {
  view.display = display;
  if (!shown().includes(view)) {
    view.late = true;                       // drawn when the second window is opened
    return view.setResult(null);
  }
  if (!display) return view.setResult(null);
  const { kind, step } = display;
  if (kind === "design") {
    const data = await ask("ratios");
    return view.display === display ? view.setResult(kind, data) : undefined;
  }
  if (kind === "loads" || kind === "reactions") {
    const names = view.names(), { kind: _, case: c, ...options } = display;
    const data = await ask(kind, c, ...(kind === "loads" ? [JSON.stringify(options)] : []), names);
    return view.display === display ? view.setResult(kind, { ...data, names }, { limits: data.range, continuous: false }) : undefined;
  }
  const own = { ...display, limits: display.range === "user" ? [display.low, display.high] : null, userScale: display.scaling === "user" ? display.scale : null };
  const more = { deformed: () => [display.cubic], diagram: () => [stressOf(display)],
    contour: () => [step, display.averaging, JSON.stringify({ stress: display.type === "stress", top: display.face === "top", groups: display.groups, deformed: display.deformed && !envelope(display.case) })] };
  const data = await ask(kind, display.case, componentOf(display), ...more[kind]());
  delete own.kind;
  return view.setResult(kind, data, own);
}

// Loads and reactions are drawn for the objects in the view: another plane, or hidden objects, ask for them again
function follow(view) {
  if (!["loads", "reactions"].includes(view.result?.kind) || view.names() === view.result.data.names) return;
  show(view, view.display).catch((error) => status(error.message, true));
}

// The windows of forms_assign.py that only change what a view shows
const display = (name) => () => {
  const view = active, now = view.display ?? {};
  openForm({ ask, name, args: now.kind === "loads" ? now : { case: now.case ?? null }, selection: () => selection,
    done: (answer) => task("Drawing…", () => show(view, answer.display)) }).catch((error) => say(NAME, `${error.message}.`));
};

// A result window. content(form values): its groups; the lists of the cases and components follow the values
function resultWindow(title, defaults, content) {
  const view = active, same = view.display?.kind === defaults.kind ? view.display : null;
  const cases = [...model.cases.filter((c) => defaults.kind !== "deformed" || !c.envelope).map((c) => c.name), ...(defaults.kind === "deformed" ? model.modes : [])];
  const start = (values) => ({ ...values, case: cases.includes(values.case) ? values.case : cases.includes(view.display?.case) ? view.display.case : cases[0] });
  const build = (values) => {
    const box = el("div", { className: "columns" }, ...content(values, cases));
    box.append(el("div", { className: "reset" }, el("button", { type: "button", onclick: () => box.replaceWith(build(start(defaults))) }, "Reset Form to Default Values"),
      el("button", { type: "button", onclick: () => box.replaceWith(build(start(same ?? defaults))) }, "Reset Form to Current Window Settings")));
    // another case or kind of scaling changes what can be chosen
    addTips(ask, { deformed: "DeformedDialog", diagram: "FrameDialog", contour: "ShellDialog" }[defaults.kind], box).catch(() => {});
    box.onchange = (e) => { if (["case", "scaling", "range", "mode", "type", "averaging", "stress_component"].includes(e.target.name)) {
      const { name } = e.target, next = build({ ...collect(), ...(name === "type" && defaults.kind === "diagram" ? { scaling: "auto" } : {}) });       // a scale for forces does not fit stresses
      box.replaceWith(next);
      (next.querySelector(`[name=${name}]:checked`) ?? next.querySelector(`[name=${name}]`))?.focus();
    } };
    return box;
  };
  const collect = () => {
    const form = windowOf(title).querySelector("form"), values = { ...defaults, ...read(form) };
    if (defaults.groups) values.groups = [...form.querySelectorAll("[data-group]:checked")].map((e) => e.dataset.group);
    if (values.mode && model.modes.includes(values.case)) values.case = model.modes[Math.min(model.modes.length, Math.max(1, values.mode)) - 1];
    return values;
  };
  const apply = () => {
    const values = collect();
    if (values.averaging === "groups" && !values.groups.length) { say(title, "Stress averaging over groups: choose at least one group with shells."); return false; }
    task(defaults.kind === "contour" ? "Drawing… (many shells take a while)" : "Drawing…", () => show(shown().includes(view) ? view : active, values));
    return undefined;
  };
  showWindow(title, build(start(same ?? defaults)), [["OK", apply, true], ["Close", null], ["Apply", () => { apply(); return false; }]]);
}

const caseGroup = (v, cases) => group("Case/Combo", row("Case/Combo Name", choice("case", cases.map((c) => [c, c]), v.case)));
const scaleGroup = (title, v) => group(title, el("div", { className: "row" }, radio("scaling", [["auto", "Automatic"], ["user", "User Defined"]], v.scaling),
  number("scale", v.scale, { disabled: v.scaling !== "user", ariaLabel: "Scale" })));
const rangeFields = (v) => [el("div", { className: "row" }, radio("range", [["auto", "Automatic"], ["user", "User Defined"]], v.range)),
  row("Minimum Value for User Contour Range", number("low", v.low, { disabled: v.range !== "user" })),
  row("Maximum Value for User Contour Range", number("high", v.high, { disabled: v.range !== "user" }))];

const deformedWindow = () => resultWindow("Display Deformed Shape", DEFORMED, (v, cases) => {
  const k = model.modes.indexOf(v.case);
  return [
    el("div", {}, caseGroup(v, cases),
      group("Multivalued Options", row("Mode", number("mode", Math.max(1, k + 1), { min: 1, max: Math.max(1, model.modes.length), step: 1, disabled: k < 0 }))), scaleGroup("Scaling", v),
      group("Contour Options", check("contours", "Draw Contours on Objects", v.contours),
        row("Contour Component", choice("component", [["U", "Resultant"], ["Ux", "Ux"], ["Uy", "Uy"], ["Uz", "Uz"]], v.component)),
        check("continuous", "Show Continuous Contours", v.continuous), ...rangeFields(v))),
    el("div", {}, group("Options", el("div", { className: "row" }, check("shadow", "Wire Shadow", v.shadow), check("cubic", "Cubic Curve", v.cubic))),
      group("Animation Controls", row("Cyclic Increments", choice("increments", [["0", "Smooth"], ...[1, 2, 3, 5, 6, 9, 15, 30].map((n) => [String(n), `${n} (${90 / n} degrees)`])], String(v.increments))),
        check("positive", "Positive Only", v.positive),
        el("button", { type: "button", onclick: animate }, "Start Animation")))];
});

const envelope = (c) => model.cases.find((x) => x.name === c)?.envelope ?? false;
const COMPONENTS = [["P", "Axial Force (P)"], ["V2", "Shear 2-2 (V2)"], ["V3", "Shear 3-3 (V3)"], ["T", "Torsion (T)"], ["M2", "Moment 2-2 (M2)"], ["M3", "Moment 3-3 (M3)"]];

const NOT_TOGETHER = "Not for an envelope: the largest and smallest forces do not act together";
const STRESS_TIPS = { S11: "Axial stress", S12: "Shear stress along axis 2", S13: "Shear stress along axis 3", SMax: "Largest principal stress", SMin: "Smallest principal stress", SVM: "Von Mises stress" };
// [name, text, why it cannot be chosen] of the components; the chosen one, or the first if the case does not have it
const components = (list, env, text = (c) => c) => list.map((c) => [c.name, text(c.name), env && !c.envelope ? NOT_TOGETHER : ""]);
const chosenOf = (list, name, first) => (list.some(([c, , no]) => c === name && !no) ? name : first);

async function diagramWindow() {
  const has = await ask("result_choices");
  resultWindow("Display Frame Forces/Stresses", DIAGRAM, (v, cases) => {
    const env = envelope(v.case), stress = v.type === "stress", all = components(has.frame_stresses, env, (c) => `${c}: ${STRESS_TIPS[c]}`);
    return [el("div", {}, caseGroup(v, cases),
      group("Multivalued Options", el("div", { className: "row" }, radio("step", [["both", "Envelope (Max and Min)"], ["max", "Max"], ["min", "Min"]], v.step, env ? "" : "For envelopes"))),
      group("Display Type", el("div", { className: "row" }, radio("type", [["force", "Force"], ["stress", "Stress"]], v.type))),
      group("Component", ...(stress ? [el("div", { className: "grid two" }, radio("stress_component", all, chosenOf(all, v.stress_component, "S11"))),
        row("Stress Point", choice("point", [["maxmin", "Stress Max/Min"], ["max", "Stress Max"], ["min", "Stress Min"], ...has.points.map((n) => [String(n), n ? String(n) : "0 (centroid)"])], v.point))]
        : [el("div", { className: "grid two" }, radio("component", COMPONENTS, v.component))])), scaleGroup("Scaling for Diagram", v),
      group("Options for Diagram", el("div", { className: "row" }, radio("style", [["fill", "Fill Diagram"], ["contours", "Fill Diagram Contours"], ["outline", "Outline Only"]], v.style)),
        check("values", "Show Values", v.values)))];
  });
}

async function contourWindow() {
  const has = await ask("result_choices");
  resultWindow("Display Shell Forces/Stresses", CONTOUR, (v, cases) => {
    const env = envelope(v.case), stress = v.type === "stress", all = components(stress ? has.shell_stresses : model.shell_forces, env);
    const chosen = stress ? chosenOf(all, v.stress_component, "S11") : chosenOf(all, v.component, "M11"), face = (c) => has.shell_stresses.find((x) => x.name === c)?.face;
    const columns = stress ? [all.filter(([c]) => face(c)), all.filter(([c]) => !face(c))] : ["F", "M", "V"].map((letter) => all.filter(([c]) => c[0] === letter));
    const groups = el("div", { className: "column list" }, has.groups.map((g) => el("label", { className: "check" }, el("input", { type: "checkbox", data: { group: g }, checked: v.groups.includes(g), disabled: v.averaging !== "groups" }), g)));
    return [
      el("div", {}, caseGroup(v, cases), group("Multivalued Options", el("div", { className: "row" }, radio("step", [["max", "Envelope Max"], ["min", "Envelope Min"]], v.step, env ? "" : "For envelopes"))),
        group("Contour Range", ...rangeFields(v)),
        group("Stress Averaging", el("div", { className: "columns" }, el("div", { className: "column" },
          radio("averaging", [["none", "None"], ["all", "At All Joints"], ["groups", "Over Groups", has.groups.length ? "" : "The model has no groups with shells"]], v.averaging)), groups)),
        group("Miscellaneous Options", check("deformed", "Show Deformed Shape", v.deformed && !env, env ? "An envelope has no single deformed shape" : ""), check("continuous", "Show Continuous Contours", v.continuous))),
      el("div", {}, group("Component Type", el("div", { className: "column" }, radio("type", [["force", "Resultant Forces"], ["stress", "Shell Stresses"]], v.type))),
        group("Component", el("div", { className: "grid three" }, columns.map((list) => el("div", { className: "column" }, radio(stress ? "stress_component" : "component", list, chosen))))),
        stress ? group("Face", el("div", { className: "row" }, radio("face", [["top", "Top (+3)"], ["bottom", "Bottom (-3)"]], v.face, face(chosen) ? "" : "The same for both faces"))) : null)];
  });
}

// --- member checks
const DESIGN = { kind: "design" };
function withoutChecks() {
  outdated(closeWindow);
  for (const v of views) if (v.display?.kind === "design") show(v, null);
}

async function startDesign() {
  if (!model.declared) return form("declare_units", {}, startDesign);
  if (!results()) {
    if (!(await question(NAME, "No results yet. Run the analysis now?", [["Yes", true, true], ["No", false]]))) return undefined;
    await run();
    if (!results()) return undefined;
  }
  const chosen = selection.filter(([kind]) => kind === "frame").length || model.frames;
  let warning = "";
  await task(`Checking ${count(chosen, "frame")}…`, async () => {
    const r = await ask("design", JSON.stringify(selection));
    take(r);
    outdated(closeWindow);
    if (r.error) {
      withoutChecks();
      return say(NAME, `The design check could not be run: ${r.error}.`);
    }
    select(selection.filter(([kind]) => kind !== "frame"), false);      // the color of the selection would hide those of the ratios
    for (const v of views) await show(v, DESIGN);
    status(r.text);
    warning = r.warning;
    return undefined;
  });
  if (warning) say(NAME, warning);
  return undefined;
}

const summary = () => task("Reading…", () => summaryWindow(ask, (frame) => { select([["frame", frame]]); }));
const steelTable = () => { closeWindow(TABLES); showTables("Reinforcement"); };
const saveDesign = async () => {
  const kind = await question("Save Design Report", "Every check of every member with its clause.", [["Report to print (HTML)", "html", true], ["Data (JSON)", "json"], ["Cancel", null]]);
  if (kind) await task("Writing…", async () => download(new Blob([await ask("design_report", kind)], { type: kind === "html" ? "text/html" : "application/json" }), `${model.name}_design.${kind}`));
};

// --- documents. The browser keeps the page setup, as the desktop program does on the computer
let page = null;
async function setPage(stored) {
  page = await ask("page_setup", stored);
}
const pageSetup = setting("page", ({ answer }) => {
  page = answer.page;
  keep("page", JSON.stringify(page));
});
const TYPES = { pdf: "application/pdf", xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", docx: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" };

// The file that a function of engine.py makes
async function saveAs(kind, name, call, ...args) {
  const made = await askWith(kind, call, ...args);
  download(new Blob([await ask("take_file")], { type: TYPES[kind] }), `${model.name}${name}.${kind}`);
  if (made.pages) status(`${$("status").textContent} (${count(made.pages, "page")})`);
}

const toPdf = (title) => question(title, `${title}: ${page.paper}, ${page.landscape ? "landscape" : "portrait"} (File > Page Setup). To print it, open the PDF file.`, [["Save as PDF", true, true], ["Cancel", false]]);

function pixels(canvas) {
  const { width, height } = canvas;
  return { width, height, data: new Uint8Array(canvas.getContext("2d").getImageData(0, 0, width, height).data.buffer) };
}

// A picture with the colours and lines of the printer. Shades of gray: as qGray of Qt
async function paperPicture(view) {
  const data = view.display?.kind === "design" ? await ask("ratios", true) : null, out = pixels(view.printed(() => pictureOf(view), data));
  return face.gray ? grayed(out) : out;
}
function grayed(out) {
  for (let k = 0; k < out.data.length; k += 4) out.data[k] = out.data[k + 1] = out.data[k + 2] = (11 * out.data[k] + 16 * out.data[k + 1] + 5 * out.data[k + 2]) >> 5;
  return out;
}

const printView = async () => {
  const view = active;
  if (await toPdf("Print View")) await task("Making the PDF file…", async () => saveAs("pdf", "_view", "print_view", await paperPicture(view)));
};
const tablesTo = (kind) => setting("tables", async ({ answer }) => {
  const chosen = JSON.stringify(answer);
  if (kind === "xlsx") await task("Making the Excel file…", () => saveAs(kind, "", "excel", chosen));
  else if (await toPdf("Print Tables")) await task("Making the PDF file…", () => saveAs(kind, "_tables", "print_tables", chosen));
}, { excel: kind === "xlsx" });

// The whole model and its deformed shape, drawn outside the screen: the views stay as they are
async function reportPictures() {
  if (!views.length) return [];
  const box = el("div", { className: "canvas" }), none = () => {};
  Object.assign(box.style, { position: "fixed", left: "-9000px", top: "0", width: "1100px", height: "720px" });
  document.body.append(box);
  const view = new View(box, face, Object.fromEntries(Object.keys(events).map((k) => [k, none])), new Set());
  try {
    Object.assign(view.options, { grid: false, joint_diaphragms: false });
    view.paper = true;
    view.renderer.setPixelRatio(2);
    view._resize();
    view.setModel(model.geometry);
    const done = face.gray ? grayed : (p) => p, out = [done(pixels(view.picture("")))], first = model.cases.find((c) => !c.envelope)?.name ?? model.modes[0];
    if (first) {
      const { kind, ...how } = DEFORMED;
      view.setResult(kind, await ask("deformed", first, "U"), { ...how, limits: null, userScale: null });
      out.push({ ...done(pixels(view.picture("", { legend: legendOf(view) }))), case: first, scale: view.result.scale });
    }
    return out;
  } finally {
    view.renderer.dispose();
    view.renderer.forceContextLoss();
    box.remove();
  }
}

async function createReport() {
  const { error } = await ask("check_report");
  if (error) return say(NAME, `${error}.`);
  if (!results()) {
    const answer = await question(NAME, "There are no results. Run the analysis first? Without it the report has only the input data.", [["Yes", "run", true], ["No", "input"], ["Cancel", null]]);
    if (!answer) return undefined;
    if (answer === "run") {
      await run();
      if (!results()) return undefined;
    }
  }
  const kind = await question("Create Report", "The calculation report. What it contains: File > Report Setup. Paper and title block: File > Page Setup.", [["PDF", "pdf", true], ["Word", "docx"], ["Cancel", null]]);
  if (!kind) return undefined;
  await task("Making the report…", async () => saveAs(kind, "_report", "calculation_report", kind, ...(await reportPictures())));
  if (kind === "docx" && !$("status").classList.contains("bad")) say("Create Report", "To see the page numbers in the list of contents, right click the list in Word and choose Update Field.");
  return undefined;
}

async function animate() {
  if (active.playing) active.stop();
  else {
    if (active.display?.kind !== "deformed") {
      const first = [...model.cases.filter((c) => !c.envelope).map((c) => c.name), ...model.modes][0];
      await task("Drawing…", () => show(active, { ...DEFORMED, case: first }));
    }
    active.play();
  }
  refresh();
}

// --- Set Display Options, as DisplayOptionsDialog of the desktop program. A name is that of the option
const OBJECTS = [["Joints", { joint_labels: "Labels", joint_restraints: "Restraints", joint_springs: "Springs", joint_diaphragms: "Joint Constraints", joint_invisible: "Invisible" }],
  ["Frames", { frame_labels: "Labels", frame_sections: "Sections", frame_local_axes: "Local Axes", frame_releases: "Releases", frame_end_offsets: "End Offsets", frame_modifiers: "Modifiers",
    frame_limits: "T/C Limits", frame_springs: "Line Springs", frames_visible: "Show" }],
  ["Areas", { shell_labels: "Labels", shell_sections: "Sections", shell_local_axes: "Local Axes", shell_modifiers: "Modifiers", shell_springs: "Area Springs", shells_visible: "Show" }],
  ["Links", { link_labels: "Labels", link_sections: "Properties", links_visible: "Show" }]];
const COLORS = [["objects", "Objects"], ["sections", "Sections"], ["materials", "Materials"], ["groups", "Selected Groups"], ["white", "White Background, Black Objects"]];

function displayOptions() {
  const o = active.options, box = ([key, label]) => check(key, label, o[key]);
  const content = [el("div", { className: "columns" }, OBJECTS.map(([title, names]) => el("div", { className: "column" }, el("b", {}, title), ...Object.entries(names).map(box)))),
    row("View by Colors of", choice("color_by", COLORS, o.color_by)), row("View Type", choice("view_type", [["standard", "Standard"], ["extrude", "Extrude"]], o.view_type)),
    ...[["grid", "Show Grid"], ["shrink", "Shrink Objects"], ["fill", "Fill Objects"], ["edges", "Show Edges"]].map(box), check("all", "Apply to All Windows", false)];
  const apply = () => {
    const { all, ...options } = read(windowOf("Display Options").querySelector("form"));
    for (const v of all ? views : [active]) v.setOptions(options);
    refresh();
    axes();
  };
  showWindow("Display Options", content, [["OK", apply, true], ["Cancel", null], ["Apply", () => { apply(); return false; }]]);
}

const option = (key) => () => { active.setOptions({ [key]: !active.options[key] }); refresh(); axes(); };

// The local axes are asked for when a view first shows them
function axes() {
  if (!model || model.geometry.axes || !views.some((v) => v.options.frame_local_axes || v.options.shell_local_axes)) return;
  task("Drawing…", async () => {
    model.geometry.axes = await ask("local_axes");
    for (const v of views) v.redraw();
  });
}

// --- selection
function select(objects, keep = true) {
  if (keep && selection.length) before.push(selection);
  selection = [...new Map(objects.map((o) => [o.join(" "), o])).values()];
  for (const v of views) v.setSelection(selection);
  showProperties();
  const of = (kind) => selection.filter(([k]) => k === kind).length;
  status(selection.length ? `Selected: ${["node", "frame", "shell", "link"].filter(of).map((k) => count(of(k), k)).join(", ")}` : "");
  refresh();
}

function toggle(object) {
  if (!object) return;
  const { kind, name } = object, rest = selection.filter(([k, n]) => k !== kind || n !== name);
  select(rest.length === selection.length ? [...selection, [kind, name]] : rest);
}

const same = ([a, b]) => ([c, d]) => a === c && b === d;
const visible = () => ["node", "frame", "shell", "link"].flatMap((kind) => active.seen[kind].map(([n]) => [kind, n]));

function invert() {
  const chosen = new Set(selection.map((o) => o.join(" "))), { nodes, frames: f, shells, links } = model.geometry;
  select(Object.entries({ node: nodes, frame: f, shell: shells, link: links }).flatMap(([kind, t]) => Object.keys(t).map((n) => [kind, n]))
    .filter((o) => !chosen.has(o.join(" ")) && !active.hidden.has(o.join(" "))));
}

function previous() {
  const last = before.pop();
  if (last) select(last, false);
  else status("There is no previous selection");
}

function escape() {
  if (active?.pen.busy) active.pen.cancel();
  else if (mode !== "select") setMode("select");
  else select([]);
}

// Select by Property, Deselect by Property, Select Groups
const selectBy = (title, button, off, only = null) => () => task("Reading…", async () => {
  const all = (await ask("choices")).filter(([, [kind]]) => !only || kind === only);
  if (!all.length) return say(title, "No groups defined.");
  const list = el("select", { multiple: true, size: 16, ariaLabel: title }, all.map(([text], k) => el("option", { value: k }, text)));
  const search = el("input", { type: "search", placeholder: "Search", oninput: () => { for (const o of list.options) o.hidden = !o.text.toLowerCase().includes(search.value.toLowerCase()); } });
  const done = () => {
    const keys = [...list.selectedOptions].map((o) => all[o.value][1]);
    task("Selecting…", async () => {
      const found = await ask("find_by", JSON.stringify(keys));
      select(off ? selection.filter((o) => !found.some(same(o))) : [...selection, ...found]);
    });
  };
  list.ondblclick = () => list.form.requestSubmit();
  showWindow(title, [search, list, el("p", { className: "hint" }, "Ctrl or Shift + click for several lines. Objects that fit any of them are taken.")], [[button, done, true], ["Cancel", null]], { modal: true });
  return undefined;
});

const duplicates = () => task("Searching…", async () => {
  const found = await ask("extra_objects");
  if (!found.length) return say("Select Duplicates", "No nodes, frames, shells or links lie on one another.");
  return select(found);
});

const hiddenIn = (view) => [...view.hidden].map((k) => [k.slice(0, k.indexOf(" ")), k.slice(k.indexOf(" ") + 1)]);

const hide = (how) => () => task("Drawing…", async () => {
  const [v, now] = [active, hiddenIn(active)];
  v.setHidden(await ask("hide", how, JSON.stringify(now), JSON.stringify(selection)));
});

function pointsOf([kind, name]) {
  const { nodes, frames: f, shells, links } = model.geometry;
  return ({ node: () => [name], frame: () => f[name]?.nodes, shell: () => shells[name]?.nodes, link: () => links[name] }[kind]() ?? []).map((n) => nodes[n]).filter(Boolean);
}

// A message: select what it names and go there
function pick(named) {
  const objects = named.filter((o) => pointsOf(o).length);              // the run may have deleted a node that a message names
  select(objects);
  active?.lookAt(objects.flatMap(pointsOf));
}

$("pick").onsubmit = (e) => {
  e.preventDefault();
  if (model && $("names").value.trim()) task("Selecting…", async () => {
    const { objects, missing } = await ask("find", $("kind").value, $("names").value);
    pick(objects);
    if (missing.length) status(`Not found: ${missing.join(", ")}`, true);
    else {
      $("names").value = "";
      $("names").blur();                    // the next keys, such as Ctrl+C, are for the selected objects
    }
  });
};

// Double click in the model tree: the desktop program edits a definition or selects elements
function openEntry({ action, name }) {
  if (action.startsWith("select_")) return task("Selecting…", async () => select(await ask("entry_objects", action, name)));
  if (action === "grid") return formOf("grid")();
  const one = { materials: "material", sections: "section", shell_sections: "shell_section", link_properties: "link_property", joint_patterns: "joint_pattern",
    combinations: "combination", spectra: "spectrum", spectrum_cases: "spectrum_case" }[action];
  if (one) return name ? formOf(one, { old: name })() : define(action)();
  if (action === "groups") return define("groups")();
  if (action === "property_sets") return sets();
  if (["load_cases", "mass_source", "rename_model", "analysis_options"].includes(action)) return formOf(action)();
  return action === "units" ? showUnits() : undefined;
}

// --- the object under the mouse
const point = (p, digits = 6) => p.map((v) => Number(v.toPrecision(digits)));
const infoBox = (text, at = null) => {
  const box = $("info");
  box.textContent = text;
  box.hidden = !text;
  box.classList.toggle("tip", Boolean(at));
  Object.assign(box.style, at ? { left: `${at[0] + 14}px`, top: `${at[1] + 10}px` } : { left: "", top: "" });
};

async function info(view, object) {
  if (!object) return infoBox("");
  const { kind, name } = object, g = model.geometry, length = model.length, { kind: drawn, data } = view.result ?? {};
  if (kind === "node") {
    const u = drawn === "deformed" ? `\nUx, Uy, Uz = ${point(data.nodes[name], 4).join(", ")} ${data.unit}` : "";
    return infoBox(`Node ${name}\nX, Y, Z = ${point(g.nodes[name]).join(", ")} ${length}${u}`);
  }
  if (kind === "link") return infoBox(`Link ${name}`);
  if (kind === "shell") {
    const { section, thickness, nodes } = g.shells[name];
    const value = drawn === "contour" ? `\n${data.title} at node ${nodes[object.node]} = ${Number(data.shells[name][object.node].toPrecision(5))} ${data.unit}` : "";
    return infoBox(`Shell ${name}\n${section}, thickness ${thickness} ${length}${value}`);
  }
  infoBox(`Frame ${name}\n${g.frames[name].section}`);
  if (drawn === "design" && !busy) return memberWindow(ask, name).catch((error) => status(error.message, true));
  if (drawn !== "diagram" || busy) return undefined;
  try {
    return infoBox(`${await ask("frame_value", view.display.case, componentOf(view.display), name, object.x, stressOf(view.display))}\n${g.frames[name].section}`);
  } catch (error) {
    return infoBox(error.message);
  }
}

let waits = null, hovered = false;

// Coordinates of a node, or the value of a diagram, when the mouse rests
function hover(view, at) {
  clearTimeout(waits);
  if (hovered) infoBox("");
  hovered = false;
  if (!at || busy) return;
  waits = setTimeout(async () => {
    const object = view.objectAt(...at, 8);
    if (object?.kind === "node") return status(`Node ${object.name}:  ${point(model.geometry.nodes[object.name]).map((v, k) => `${"XYZ"[k]}=${v}`).join("  ")}`);
    const on = view.diagramAt(at);
    if (!on || busy) return undefined;
    const now = waits, text = await ask("frame_value", view.display.case, componentOf(view.display), on.name, on.x, stressOf(view.display)).catch(() => "");
    if (now !== waits) return undefined;
    const [box, all] = [view.element.getBoundingClientRect(), $("views").getBoundingClientRect()];
    infoBox(text, [at[0] + box.left - all.left, at[1] + box.top - all.top]);
    hovered = true;
    return undefined;
  }, 120);
}

// --- Data Tables
const TABLES = "Data Tables", PAGE = 500;
function cellText(v) {
  if (typeof v !== "number") return v ?? "";
  const a = Math.abs(v);
  return a === 0 ? "0" : Number.isInteger(v) && a < 1e6 ? String(v) : a < 1e-3 || a >= 1e6 ? v.toExponential(4) : v.toFixed(4);
}


function cells(values, tag) {
  return el("tr", {}, values.map((v) => el(tag, { className: typeof v === "number" ? "number" : "" }, String(cellText(v)))));
}

// Tables with a row for each object and case: one case at a time. The others are short.
const BY_CASE = ["Joint displacements", "Support reactions", "Frame forces", "Shell forces", "Link forces"];

function showTables(wanted = null) {
  const old = windowOf(TABLES), last = wanted ?? old?.querySelector("#table").value;
  const name = model.tables.includes(last) ? last : results() && !old ? "Base reactions" : model.tables[0];
  const table = choice("table", model.tables.map((t) => [t, t]), name), cases = choice("case", model.cases.map((c) => [c.name, c.name]), active?.display?.case);
  const each = row("Case", cases), rows = el("span"), more = el("button", { type: "button", hidden: true }, "Show more"), result = el("table", { id: "result" });
  Object.assign(table, { id: "table" });
  Object.assign(cases, { id: "tablecase" });
  const fill = () => task("Reading the table…", async () => {
    each.hidden = !results() || !BY_CASE.includes(table.value);
    const data = await ask("table", table.value, each.hidden ? "" : cases.value);
    let n = 0;
    result.replaceChildren(cells(data.header, "th"));
    more.onclick = () => {
      result.append(...data.rows.slice(n, n + PAGE).map((r) => cells(r, "td")));
      n = Math.min(n + PAGE, data.rows.length);
      more.hidden = n === data.rows.length;
      rows.textContent = more.hidden ? `${n} rows` : `${n} of ${data.rows.length} rows`;
    };
    more.onclick();
  });
  table.onchange = cases.onchange = fill;
  const content = [el("div", { className: "row" }, row("Table", table), each, rows, more), el("div", { className: "scroll" }, result)];
  if (old) old.querySelector(".content").replaceChildren(...content);
  else showWindow(TABLES, content, [["Close", null, true]], { resize: true });
  if (busy) setTimeout(function wait() { if (busy) setTimeout(wait, 50); else fill(); }, 50);
  else fill();
}

// --- what every command does here: [function, what it needs (see missing), checked()]. All others are only in the desktop program
const look = (name) => () => { active.setView(name); refresh(); };
const sets = define("property_sets:frame_modifiers");
const forms = (needs, names) => Object.fromEntries(Object.entries(names).map(([key, name]) => [key, [formOf(name), needs]]));
const options = (...names) => Object.fromEntries(names.map((name) => [`option:${name}`, [option(name), "view", () => active?.options[name]]]));
const tools = (...names) => Object.fromEntries(names.map(([key, name]) => [key, [drawing(name), "view", () => mode === name]]));
const COMMANDS = {
  a_undo: [() => change("undo"), "undo"], a_redo: [() => change("redo"), "redo"], a_delete: [() => change("delete", {}), "selection"],
  a_grid: [formOf("grid"), "model"], a_mat: [define("materials"), "model"], a_sec: [define("sections"), "model"], a_ssec: [define("shell_sections"), "model"],
  a_lprop: [define("link_properties"), "model"], a_psets: [sets, "model"], a_constraints: [define("constraints"), "model"], a_patterns: [define("joint_patterns"), "model"],
  a_groups: [define("groups"), "model"], a_combos: [define("combinations"), "model"], a_spectra: [define("spectra"), "model"], a_quakes: [define("spectrum_cases"), "model"],
  ...forms("model", { a_cases: "load_cases", a_mass: "mass_source", a_floor: "joint_constraints" }), ...forms("selection", { a_group_assign: "to_group" }),
  ...forms("nodes", { a_restraint: "restraint", a_spring: "springs", a_nmass: "mass", a_npattern: "pattern_values", a_link1: "one_joint_links", a_link2: "two_joint_link",
    a_nload: "node_load", a_settle: "settlement" }),
  ...forms("frames", { a_fsec: "frame_section", a_release: "releases", a_angle: "angle", a_mods: "modifiers", a_tclim: "limits", a_offsets: "end_offsets", a_wall: "wall",
    a_lspring: "line_springs", a_fdesign: "design_data", a_dload: "line_load", a_pload: "point_load", a_slab: "slab_load", a_ftemp: "temperature" }),
  ...forms("shells", { a_ssec_assign: "assign_shell_section", a_sangle: "shell_angle", a_smods: "shell_modifiers", a_aspring: "area_springs", a_sload: "shell_load",
    a_spress: "shell_pressure", a_stemp: "shell_temperature" }),
  ...options("joint_restraints", "joint_springs", "joint_diaphragms", "frame_releases", "frame_end_offsets", "frame_modifiers", "frame_limits", "frame_springs", "frame_local_axes",
    "shell_modifiers", "shell_springs", "shell_local_axes"),
  a_loads: [display("show_loads"), "view"], a_react: [display("show_reactions"), "shape"],
  ...tools(["a_dnode", "node"], ["a_dframe", "frame"], ["a_qframe", "quick_frame"], ["a_qbeam", "quick_beam"], ["a_qbrace", "quick_brace"], ["a_dshell", "shell"],
    ["a_rshell", "rect_shell"], ["a_pshell", "poly_shell"], ["a_qshell", "quick_shell"], ["a_dlink1", "link1"], ["a_dlink2", "link2"], ["a_reshape", "reshape"]), ...snapTo,
  a_cut: [() => change("cut", {}), "selection"], a_copy: [copyThem(false), "selection"], a_copy_assigns: [copyThem(true), "selection"],
  a_paste: [formOf("offset", { paste: true }), "model"], ...forms("selection", { a_move: "offset", a_replicate: "replicate", a_extrude: "extrude", a_merge: "merge", a_paste_assigns: "paste_assigns" }),
  ...forms("nodes", { a_coords: "coordinates", a_align: "align" }), ...forms("frames", { a_divide: "divide" }), ...forms("shells", { a_mesh: "mesh" }),
  ...forms("model", { a_template: "template", a_merge_dup: "merge_duplicates" }), a_labels: [() => form("labels", {}, null, relabelled).catch((error) => say(NAME, `${error.message}.`)), "model"],
  a_nudge_left: nudge(-1, 0), a_nudge_right: nudge(1, 0), a_nudge_up: nudge(0, 1), a_nudge_down: nudge(0, -1),
  a_crossings: [() => change("crossings", {}), "frames"], a_join: [() => change("join", {}), "frames"], a_dbedit: [cellEditor, "model"],
  a_import_s2k: [choose(".s2k,.$2k", readS2k), "ready"], a_import_dxf: [choose(".dxf", readDxf), "model"], a_export_s2k: [exported("s2k"), "model"], a_export_dxf: [exported("dxf"), "model"],
  a_new: [newModel, "ready"], a_open: [openFile, "ready"], a_save: [save, "model"], a_saveas: [save, "model"], a_picture: [picture, "view"], a_copy_picture: [copyPicture, "view"],
  a_3d: [look("3D"), "view"], a_xy: [look("XY"), "view"], a_xz: [look("XZ"), "view"], a_yz: [look("YZ"), "view"],
  a_up: [() => active.moveLevel(1), "plane"], a_down: [() => active.moveLevel(-1), "plane"],
  a_rotate: [() => setMode(mode === "rotate" ? "select" : "rotate"), "view", () => mode === "rotate"],
  a_zoom: [() => { active.rememberZoom(); active.fit(); }, "view"], a_zoom_box: [() => setMode(mode === "zoom" ? "select" : "zoom"), "view"],
  a_zoom_in: [() => { active.rememberZoom(); active.zoom(active.look.zoom); }, "view"], a_zoom_out: [() => { active.rememberZoom(); active.zoom(1 / active.look.zoom); }, "view"],
  a_zoom_prev: [() => active.previousZoom() || status("There is no previous zoom"), "view"],
  a_show_grid: [option("grid"), "view", () => active?.options.grid], a_lab_n: [option("joint_labels"), "view", () => active?.options.joint_labels],
  a_lab_f: [option("frame_labels"), "view", () => active?.options.frame_labels], a_lab_s: [option("shell_labels"), "view", () => active?.options.shell_labels],
  a_dispopt: [displayOptions, "view"],
  a_only: [hide("only"), "selection"], a_hide: [hide("removal"), "selection"], a_show_all: [() => active.setHidden([]), "view"],
  a_two: [() => showTwo(!two), "view", () => two], "dock:tree": [() => { $("tree").hidden = !$("tree").hidden; refresh(); }, "", () => !$("tree").hidden],
  a_select: [() => setMode("select"), "", () => mode === "select"], a_sel_all: [() => select([...selection, ...visible()]), "view"], a_sel_inv: [invert, "view"],
  a_sel_prev: [previous, "model"], a_sel_clear: [() => select([]), "model"], a_esc: [escape, ""], a_sel_dup: [duplicates, "model"],
  a_sel_by: [selectBy("Select by Property", "Select", false), "model"], a_desel_by: [selectBy("Deselect by Property", "Deselect", true), "model"],
  a_sel_group: [selectBy("Select Groups", "Select", false, "group"), "model"],
  a_check: [checkModel, "model"], a_messages: [() => { $("messages").hidden = false; }, "model"], a_run: [run, "model"], a_last_run: [lastRun, "results"],
  a_log: [log, "model"], a_lock: [lock, "model", () => model?.locked ?? false],
  a_undeformed: [() => { closeWindow("Display Deformed Shape"); show(active, null); refresh(); }, "view"], a_deformed: [deformedWindow, "shape"], a_forces: [diagramWindow, "diagrams"],
  a_shellf: [contourWindow, "contours"], a_animate: [animate, "shape", () => active?.playing ?? false], a_tables: [() => { showTables(); $("table").focus(); }, "model"],
  a_dset: [setting("design_settings"), "model"], a_dcheck: [startDesign, "frame"], a_dratio: [() => task("Drawing…", () => show(active, DESIGN)), "design"], a_dsum: [summary, "checks"],
  a_dsteel: [steelTable, "steel"], a_dsave: [saveDesign, "checks"],
  a_project: [setting("project"), "model"], a_page: [pageSetup, "ready"], a_print: [printView, "view"], a_print_tables: [tablesTo("pdf"), "model"], a_excel: [tablesTo("xlsx"), "model"],
  a_report_setup: [setting("report_setup"), "model"], a_report: [createReport, "model"],
  a_options: [formOf("analysis_options"), "model"], a_prefs: [setting("preferences", keptLooks), "ready"], a_dims: [setting("dimensions", keptLooks), "model"],
  a_dcolors: [() => setting("display_colors", keptLooks, { by_objects: active?.options.color_by === "objects" })(), "ready"], a_ocolors: [setting("output_colors", keptLooks), "ready"],
  a_tips: [() => { help.on = !help.on; keep("tips", help.on ? "" : "off"); refresh(); }, "", () => help.on],
  a_named: [savedViews, "view"], a_limits: [limits, "view"], a_measure: [measuring, "view", () => mode === "measure"],
  a_plane: [() => { bounding = !bounding; planesChanged(); refresh(); }, "view", () => bounding],
  a_props: [() => { $("properties").hidden = !$("properties").hidden; keep("properties", $("properties").hidden ? "" : "on"); refresh(); properties.show(); }, "model", () => !$("properties").hidden],
  a_help: [() => showWindow("How to use RafiStruct Web", $("guide").content.cloneNode(true), [["Close", null, true]], { resize: true }), ""],
  a_about: [() => showWindow("About RafiStruct Web", $("about").content.cloneNode(true), [["Close", null, true]], { modal: true }), ""],
};

// Why a command cannot be used now, or ""
function missing(key) {
  const needs = COMMANDS[key]?.[1];
  if (needs === undefined) return DESKTOP;
  if (!needs) return "";
  if (!ready) return "Python is still loading";
  if (needs === "ready") return "";
  if (!model) return NO_MODEL;
  if (needs === "model") return "";
  if (needs === "undo" || needs === "redo") return model[needs] ? "" : `There is nothing to ${needs}`;
  if (needs === "frame") return model.frames ? "" : "The model has no frames";
  if (["design", "checks", "steel"].includes(needs) && !model.design) return "Run Design > Start Design Check first";
  if (needs === "checks") return "";
  if (needs === "steel") return model.design.steel ? "" : "The last design check has no concrete member with a reinforcement layout. Give it in Define > Frame Sections";
  const kind = { nodes: "node", frames: "frame", shells: "shell" }[needs];
  if (kind) return selection.some(([k]) => k === kind) ? "" : `Select ${needs} first`;
  if (["results", "shape", "diagrams", "contours"].includes(needs) && !results()) return NO_RESULTS;
  if (needs !== "results" && !active) return "This browser has no WebGL";
  if (needs === "plane" && active.view === "3D") return "For plans and elevations";
  if (needs === "selection" && !selection.length) return "Select something first";
  if (needs === "diagrams" && !model.frames) return "The model has no frames";
  return needs === "contours" && !model.shells ? "The model has no shells" : "";
}

const commands = new Commands(face.commands, (key) => {
  const off = missing(key);
  if (off) return status(`${face.commands[key].text.replace(/\.\.\.$/, "")}: ${off[0].toLowerCase()}${off.slice(1)}`);
  return busy && !["", "view"].includes(COMMANDS[key][1]) ? undefined : COMMANDS[key][0]();
});

const properties = new Properties({ element: $("properties"), ask, title: NAME, change, selection: () => selection, say: (text) => status(`${text}. The model was not changed`, true) });
const showProperties = () => { if (model) properties.show().catch((error) => status(error.message, true)); };

function refresh() {
  commands.update(Object.fromEntries(Object.keys(face.commands).map((key) => [key, { off: missing(key), on: COMMANDS[key]?.[2]?.() }])));
  frames.forEach((f, k) => f.classList.toggle("active", views[k] === active && shown().length > 1));
}

// --- the parts of the page. Open Sample is where the desktop program has Open Recent
const sampleMenu = ["Open Sample", samples];
const menus = face.menus.map(([title, entries]) => [title, title === "&File" ? entries.flatMap((e) => (e === "a_open" ? [e, sampleMenu] : [e])) : entries]);
menuBar($("menus"), menus, commands);
$("quick").append(...[...face.fixed, null, ...face.quick].map((key) => (key ? commands.button(key, commands.icon(key)) : el("hr"))));
$("draw").append(...face.draw.map((key) => (key ? commands.button(key, commands.icon(key)) : el("hr"))));
const file = face.file.map(([title, keys]) => [title, title === "Model" ? keys.flatMap((k) => (k === "a_open" ? [k, sampleMenu] : [k])) : keys]);
const ribbon = new Ribbon($("tabs"), $("ribbon"), face.tabs, file, commands);
for (const b of document.querySelectorAll("#start [data-command]")) b.onclick = () => commands.run(b.dataset.command);
for (const dock of document.querySelectorAll(".dock")) dock.querySelector(".close").onclick = () => {
  dock.hidden = true;
  if (dock.id === "properties") keep("properties", "");
  refresh();
};
$("properties").hidden = kept("properties") !== "on";
$("units").onclick = showUnits;
help.on = kept("tips") !== "off";
if (narrow.matches) ribbon.open(face.tabs.find((t) => t.title === "Analyze"));     // the first tab has only commands that a phone does not need
arrange();
refresh();

// --- keys of the desktop program. The browser keeps Ctrl+N, Ctrl+T and Ctrl+W for itself
const KEYS = new Map(Object.entries(face.commands).filter(([key, c]) => c.keys && COMMANDS[key]).map(([key, c]) => [c.keys, key]));
addEventListener("keydown", (e) => {
  const typing = e.target.matches("input:not([type=checkbox], [type=radio]), select, textarea"), inWindow = e.target.closest("dialog");
  if (e.key === "Escape" && document.querySelector(".popup")) return closePopup();
  if (e.key === "Escape" && inWindow) return inWindow.matches(":modal") ? undefined : closeWindow(inWindow.ariaLabel);
  const name = { Escape: "Esc", Delete: "Del", PageUp: "PgUp", PageDown: "PgDown" }[e.key] ?? (e.key.length === 1 ? e.key.toUpperCase() : e.key.replace("Arrow", ""));
  const keys = `${e.ctrlKey || e.metaKey ? "Ctrl+" : ""}${e.shiftKey ? "Shift+" : ""}${name}`;
  if (keys === "Ctrl+F1") { e.preventDefault(); return ribbon.fold(!ribbon.folded); }
  const key = KEYS.get(keys);
  if (!key || document.querySelector("dialog:modal") || (typing && !/^F\d+$/.test(name) && keys !== "Ctrl+S" && keys !== "Ctrl+O")) return undefined;
  if (keys === "Ctrl+C" && !getSelection().isCollapsed) return undefined;         // marked text of the page
  e.preventDefault();
  return commands.run(key);
});
