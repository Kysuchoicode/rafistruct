// The page. It shows what engine.py answers and calculates no results itself.
import { View, bands, short } from "./view.js";

const $ = (id) => document.getElementById(id);
const worker = new Worker(new URL("worker.js", import.meta.url), { type: "module" });
const waiting = new Map();
let calls = 0;

function ask(call, ...args) {
  return new Promise((resolve, reject) => {
    waiting.set(++calls, { resolve, reject });
    worker.postMessage({ id: calls, call, args });
  });
}

worker.onmessage = ({ data }) => {
  if (data.progress) return status(`${data.progress}…`);
  if (data.failed) return status(`RafiStruct could not start: ${data.failed}`, true);
  if (data.ready) {
    $("version").textContent = data.ready;
    status("Ready. Make a new model, open a model file (.scm) or choose a sample.");
    return enable(true);
  }
  const { resolve, reject } = waiting.get(data.id);
  waiting.delete(data.id);
  if (data.error === undefined) resolve(data.value);
  else reject(new Error(data.error));
};
worker.onerror = (event) => status(`RafiStruct could not start: ${event.message || "this browser cannot run it"}`, true);

let model = null, results = null;           // the answers of open_model or new_model, and of run
let view = null;
try {
  view = new View($("view"), picked);
} catch {
  $("title").textContent = "No 3D view: this browser has no WebGL. The analysis and the tables work.";
}

function enable(on) {
  for (const id of ["new", "file", "sample"]) $(id).disabled = !on;
  for (const id of ["run", "save"]) $(id).disabled = !on || !model;
  $("show").disabled = !on || !results;
  $("options").disabled = !on || !model;
  $("table").disabled = $("tablecase").disabled = $("more").disabled = !on;
}

function status(text, bad = false) {
  $("status").textContent = text;
  $("status").classList.toggle("bad", bad);
}

// One task at a time: the controls are off until it ends
async function task(text, work) {
  enable(false);
  status(text);
  try {
    await work();
  } catch (error) {
    status(error.message, true);
  }
  enable(true);
}

function fill(select, entries, value = select.value) {
  select.replaceChildren(...entries.map(([v, text]) => new Option(text, v)));
  if (entries.some(([v]) => v === value)) select.value = value;
}

function messages(list) {
  $("messages").replaceChildren(...list.map((m) => {
    const li = document.createElement("li");
    li.className = m.kind;
    li.textContent = m.text;
    return li;
  }));
}

// --- the model
async function opened(name, answer) {
  model = answer;
  results = null;
  $("model").textContent = `${model.name} (${model.units ?? "units not stated"}): ${model.nodes} nodes, ${model.frames} frames, ${model.shells} shells, `
    + `${model.cases.length} load cases, ${model.combinations.length} combinations`;
  messages(model.messages);
  $("display").value = "";
  picked(null);
  view?.setModel(model.geometry);
  await display();
  $("tables").hidden = false;
  fill($("table"), model.tables.map((t) => [t, t]));
  await showTable();
  status(`${name} is open. Run Analysis calculates it.`);
}

$("sample").onchange = () => {
  const { value, selectedOptions: [option] } = $("sample");
  if (!value) return;
  task("Opening…", async () => {
    const answer = await fetch(new URL(`samples/${value}`, import.meta.url));
    if (!answer.ok) throw new Error(`${option.text}: ${answer.status} ${answer.statusText}`);
    await opened(option.text, await ask("open_model", await answer.text()));
  });
};

$("file").onchange = () => {
  const [file] = $("file").files;
  if (file) task("Opening…", async () => {
    await opened(file.name, await ask("open_model", await file.text()));
    $("sample").value = "";
  });
  $("file").value = "";                    // so that the same file can be opened again
};

$("save").onclick = () => task("Saving…", async () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([await ask("model_file")], { type: "application/json" }));
  link.download = `${model.name.replace(/[\\/:*?"<>|]+/g, "_")}.scm`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  status(`${link.download} was given to the browser to save. The desktop program opens it.`);
});

// --- ready templates: [label, value, smallest, step], in the order of the functions in rafistruct.gui.templates
const count = (label, value, least = 1) => [label, value, least, 1], size = (label, value) => [label, value, 0.1, "any"];
const KINDS = {
  frame_3d: [count("Bays along X", 2), size("Bay along X (m)", 6), count("Bays along Y", 2), size("Bay along Y (m)", 5), count("Storeys", 3),
    size("Storey height (m)", 3.6), ["Slabs", true], count("Elements per slab side", 4)],
  frame_2d: [count("Bays", 3), size("Bay (m)", 6), count("Storeys", 3), size("Storey height (m)", 3.6)],
  beam: [count("Spans", 3), size("Span (m)", 6)],
  truss: [["Type", ["Pratt", "Howe", "Warren", "Triangular roof"]], count("Panels", 6, 2), size("Panel (m)", 2), size("Height (m)", 2)],
};

function fields() {
  $("fields").replaceChildren(...KINDS[$("kind").value].map(([text, value, least, step]) => {
    const label = document.createElement("label");
    const input = document.createElement(Array.isArray(value) ? "select" : "input");
    if (Array.isArray(value)) fill(input, value.map((v) => [v, v]));
    else if (value === true) Object.assign(input, { type: "checkbox", checked: true });
    else Object.assign(input, { type: "number", min: least, step, value, required: true });
    label.append(text, input);
    return label;
  }));
}
$("kind").onchange = fields;
$("help").onclick = () => $("guide").showModal();
$("new").onclick = () => { fields(); $("dialog").returnValue = ""; $("dialog").showModal(); };
$("dialog").onclose = () => {
  if ($("dialog").returnValue !== "ok") return;
  const values = [...$("fields").querySelectorAll("input, select")].map((i) => (i.type === "checkbox" ? i.checked : i.type === "number" ? Number(i.value) : i.value));
  task("Making the model…", async () => {
    await opened("The new model", await ask("new_model", $("kind").value, JSON.stringify(values)));
    $("sample").value = "";
  });
};

// --- the analysis
$("run").onclick = () => task("Running the analysis…", async () => {
  results = null;
  const r = await ask("run");
  messages(r.messages);
  fill($("table"), r.tables.map((t) => [t, t]), r.error === null ? "Base reactions" : undefined);
  if (r.error === null) results = r;
  model.geometry = r.geometry;
  if (view) view.model = r.geometry;
  $("display").value = results && view ? (model.frames || model.shells ? "deformed" : "") : "";
  await display();
  await showTable();
  if (r.error !== null) return status(`Analysis failed: ${r.error}`, true);
  const balance = r.equilibrium === null ? "" : ` Largest difference of reaction and load: ${r.equilibrium.toExponential(1)}.`;
  status(`Analysis finished in ${r.seconds.toFixed(1)} s, ${r.unknowns} equations.${balance}`);
});

// --- what the view shows
let drawn = null;                           // {kind, data}
const envelope = () => results?.cases.find((c) => c.name === $("case").value)?.envelope ?? false;

// The lists follow the display: only what has a meaning can be chosen
function lists() {
  const kind = $("display").value;
  for (const option of $("display").options) {
    option.disabled = (option.value === "diagram" && !model?.frames) || (option.value === "contour" && !model?.shells);
  }
  const cases = (results?.cases ?? []).filter((c) => kind !== "deformed" || !c.envelope).map((c) => c.name);
  fill($("case"), [...cases, ...(kind === "deformed" ? results?.modes ?? [] : [])].map((c) => [c, c]));
  const components = { deformed: [["U", "|U|"], ["Ux", "Ux"], ["Uy", "Uy"], ["Uz", "Uz"]], diagram: (results?.forces ?? []).map((c) => [c, c]),
    contour: (results?.shell_forces ?? []).filter((c) => c.envelope || !envelope()).map((c) => [c.name, c.name]) }[kind] ?? [];
  const usual = { deformed: "U", diagram: "M3", contour: "M11" }[kind], now = $("component").value;
  fill($("component"), components, components.some(([v]) => v === now) ? now : usual);
  for (const id of ["case", "component"]) $(id).parentElement.hidden = !kind;
  $("step").parentElement.hidden = kind !== "contour" || !envelope();
  $("scale").parentElement.hidden = !["deformed", "diagram"].includes(kind);
  $("play").hidden = kind !== "deformed";
}

async function display() {
  lists();
  const kind = $("display").value, c = $("case").value, component = $("component").value;
  $("play").textContent = "Animate";
  drawn = null;
  if (kind) {
    const args = kind === "contour" ? [c, component, $("step").value] : [c, component];
    drawn = { kind, data: await ask({ deformed: "deformed", diagram: "diagram", contour: "contour" }[kind], ...args) };
  }
  view?.setResult(kind || null, drawn?.data, scale());
  titles();
}

const factor = () => 10 ** Number($("scale").value);
const scale = () => (drawn?.kind === "deformed" ? drawn.data.scale * factor() : factor());

function titles() {
  const { kind, data } = drawn ?? {};
  if (!view) return;
  $("title").replaceChildren();
  $("legend").hidden = true;
  if (!kind) return;
  const small = document.createElement("small"), unit = data.unit && ` (${data.unit})`;
  $("title").append(`${$("case").value}: ${data.title}${unit}`, small);
  small.textContent = kind === "deformed" ? `Deformed shape, scale x${short(scale())}` : kind === "diagram"
    ? `Moments on the tension side.${envelope() ? " Both curves: largest and smallest values." : ""} Click a diagram for its value.` : data.note;
  const range = view.result?.range;
  if (!range) return;
  const title = document.createElement("b"), bar = document.createElement("div"), ticks = document.createElement("div");
  title.textContent = data.title;
  bar.className = "bar";
  ticks.className = "ticks";
  const n = bands.length;
  bar.style.background = `linear-gradient(to top, ${bands.map((b, k) => `rgb(${b}) ${(100 * k) / n}% ${(100 * (k + 1)) / n}%`).join(", ")})`;
  ticks.append(...[1, 0.75, 0.5, 0.25, 0].map((t) => {
    const s = document.createElement("span");
    s.textContent = short(range[0] + t * (range[1] - range[0]));
    return s;
  }));
  $("legend").replaceChildren(title, bar, ticks);
  $("legend").hidden = false;
}

for (const id of ["display", "case", "component", "step"]) {
  $(id).onchange = () => {
    const before = $("status").textContent;
    task($("display").value === "contour" ? "Drawing… (many shells take a while)" : "Drawing…", async () => { picked(null); await display(); status(before); });
  };
}
$("scale").oninput = () => { view?.setScale(scale()); titles(); $("play").textContent = "Animate"; };
$("play").onclick = () => {
  if (!view) return;
  if (view.playing) view.stop();
  else view.play();
  $("play").textContent = view.playing ? "Stop" : "Animate";
};
for (const id of ["extrude", "values", "nodes", "frames", "shells"]) $(id).onchange = () => view?.setOptions({ [id]: $(id).checked });
for (const button of $("cameras").children) button.onclick = () => (button.dataset.view ? view?.look(button.dataset.view) : view?.fit());

// --- the clicked object
async function picked(object) {
  const box = $("info"), show = (text) => { box.textContent = text; box.hidden = !text; };
  if (!object) return show("");
  const { kind, name } = object, g = model.geometry, length = model.length;
  if (kind === "node") {
    const u = drawn?.kind === "deformed" ? `\nUx, Uy, Uz = ${drawn.data.nodes[name].map((v) => Number(v.toPrecision(4))).join(", ")} ${drawn.data.unit}` : "";
    return show(`Node ${name}\nX, Y, Z = ${g.nodes[name].map((v) => Number(v.toPrecision(6))).join(", ")} ${length}${u}`);
  }
  if (kind === "shell") {
    const { section, thickness, nodes } = g.shells[name];
    const value = drawn?.kind === "contour" ? `\n${drawn.data.title} at node ${nodes[object.node]} = ${Number(drawn.data.shells[name][object.node].toPrecision(5))} ${drawn.data.unit}` : "";
    return show(`Shell ${name}\n${section}, thickness ${thickness} ${length}${value}`);
  }
  show(`Frame ${name}\n${g.frames[name].section}`);
  if (drawn?.kind !== "diagram") return;
  try {
    const text = await ask("frame_value", $("case").value, $("component").value, name, object.x);
    if (view.selected === object) show(`${text}\n${g.frames[name].section}`);
  } catch (error) {
    show(error.message);
  }
}

// --- tables
const PAGE = 500;
let rows = [], shownRows = 0;

function number(v) {
  if (typeof v !== "number") return v ?? "";
  const a = Math.abs(v);
  return a === 0 ? "0" : Number.isInteger(v) && a < 1e6 ? String(v) : a < 1e-3 || a >= 1e6 ? v.toExponential(4) : v.toFixed(4);
}

function row(cells, tag) {
  const tr = document.createElement("tr");
  for (const c of cells) {
    const cell = document.createElement(tag);
    cell.textContent = number(c);
    if (typeof c === "number") cell.className = "number";
    tr.append(cell);
  }
  return tr;
}

function moreRows() {
  $("result").append(...rows.slice(shownRows, shownRows + PAGE).map((r) => row(r, "td")));
  shownRows = Math.min(shownRows + PAGE, rows.length);
  $("more").hidden = shownRows === rows.length;
  $("rows").textContent = shownRows === rows.length ? `${rows.length} rows` : `${shownRows} of ${rows.length} rows`;
}
$("more").onclick = moreRows;

// Tables with a row for each object and case: one case at a time. The others are short.
const BY_CASE = ["Joint displacements", "Support reactions", "Frame forces", "Shell forces", "Link forces"];

async function showTable() {
  const name = $("table").value, each = results !== null && BY_CASE.includes(name);
  fill($("tablecase"), (results?.cases ?? []).map((c) => [c.name, c.name]));
  $("tablecase").parentElement.hidden = !each;
  const data = await ask("table", name, each ? $("tablecase").value : "");
  $("result").replaceChildren(row(data.header, "th"));
  [rows, shownRows] = [data.rows, 0];
  moreRows();
}
for (const id of ["table", "tablecase"]) {
  $(id).onchange = () => {
    const before = $("status").textContent;
    task("Reading the table…", async () => { await showTable(); status(before); });
  };
}
