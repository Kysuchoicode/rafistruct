// The page. It shows what engine.py answers and calculates nothing itself.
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
    status("Ready. Open a sample or a model file.");
    return enable(true);
  }
  const { resolve, reject } = waiting.get(data.id);
  waiting.delete(data.id);
  if (data.error === undefined) resolve(data.value);
  else reject(new Error(data.error));
};
worker.onerror = (event) => status(`RafiStruct could not start: ${event.message || "this browser cannot run it"}`, true);

let modelOpen = false;
function enable(on) {
  $("sample").disabled = $("file").disabled = !on;
  $("run").disabled = !on || !modelOpen;
}

function status(text, bad = false) {
  $("status").textContent = text;
  $("status").classList.toggle("bad", bad);
}

function number(v) {
  if (typeof v !== "number") return v ?? "";
  const a = Math.abs(v);
  return a === 0 ? "0" : a < 1e-3 || a >= 1e6 ? v.toExponential(4) : v.toFixed(4);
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

function table(element, data) {
  element.replaceChildren();
  if (data) element.append(row(data.header, "th"), ...data.rows.map((r) => row(r, "td")));
}

function messages(list) {
  $("messages").replaceChildren(...list.map((m) => {
    const li = document.createElement("li");
    li.className = m.kind;
    li.textContent = m.text;
    return li;
  }));
}

// One task at a time: the buttons are off until it ends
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

async function open(name, text) {
  const m = await ask("open_model", text);
  modelOpen = true;
  $("model").textContent = `${m.name} (${m.units ?? "units not stated"}): ${m.nodes} nodes, ${m.frames} frames, ${m.shells} shells, `
    + `${m.cases.length} load cases, ${m.combinations.length} combinations`;
  table($("reactions"), null);
  messages(m.messages);
  status(`${name} is open.`);
}

$("sample").onchange = () => {
  const { value, selectedOptions: [option] } = $("sample");
  if (!value) return;
  task("Opening…", async () => {
    const answer = await fetch(`samples/${value}`);
    if (!answer.ok) throw new Error(`${option.text}: ${answer.status} ${answer.statusText}`);
    await open(option.text, await answer.text());
  });
};

$("file").onchange = () => {
  const [file] = $("file").files;
  $("file").value = "";                    // so that the same file can be opened again
  if (file) task("Opening…", async () => { await open(file.name, await file.text()); $("sample").value = ""; });
};

$("run").onclick = () => task("Running the analysis…", async () => {
  const r = await ask("run");
  table($("reactions"), r.base_reactions);
  messages(r.messages);
  if (r.error !== null) return status(`Analysis failed: ${r.error}`, true);
  const balance = r.equilibrium === null ? "" : ` Largest difference of reaction and load: ${r.equilibrium.toExponential(1)}.`;
  status(`Analysis finished in ${r.seconds.toFixed(1)} s, ${r.unknowns} equations.${balance}`);
});
