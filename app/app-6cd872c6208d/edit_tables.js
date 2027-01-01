// Edit > Interactive Database Editing (ROADMAP 19.4), as EditTablesDialog of tables_ui.py. The cells are texts that stay here; table_editing.py reads, checks and applies them.
import { choice, el, question, row, showWindow } from "./ui.js";

export const EDIT = "Interactive Database Editing";
const HEIGHT = 24, MOST = 1000;             // pixels of a row; rows of the list of changes
const HINT = "Ctrl+C and Ctrl+V work with cells of Excel. The name in the first column says which object a row is: a new name makes an object, a missing one deletes it with "
  + "its loads, and a row in which only the name is new renames the object. In the load tables every row is one load. What a table does not show stays as it is.";

const blank = (cells) => cells.every((t) => !t.trim());
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// Text that a spreadsheet pastes as cells, as table_editing.to_clipboard: the copy event of the browser cannot wait for Python
const toClipboard = (rows) => rows.map((r) => (r.length === 1 && !r[0] ? '""' : r.map((t) => (/[\t"\r\n]/.test(t) ? `"${t.replaceAll('"', '""')}"` : t)).join("\t"))).map((t) => `${t}\n`).join("");

// ask(call, ...) is a question to engine.py, done(answer) shows the changed model, analysed(): will results be deleted?
export async function editTables({ ask, title, selection, permit, done, analysed }) {
  let name, sign = (1.5).toLocaleString().includes(",") ? "," : ".", table, rows = [], loaded = [], steps = [], wrong = new Map(), anchor = [0, 0], end = [0, 0], editor = null, busy = false;
  const tables = el("select", { ariaLabel: "Table" }), decimal = choice("decimal", [[".", "Point: 1.5"], [",", "Comma: 1,5"]], sign);
  decimal.title = "As in your Excel. Thousands are written without a separator.";
  const head = el("thead"), body = el("tbody"), columns = el("colgroup"), view = el("div", { className: "scroll cells", tabIndex: 0, ariaLabel: "Cells" }, el("table", {}, columns, head, body));
  const list = el("ul", { className: "faults", hidden: true }), info = el("p", { className: "told", role: "status" });
  const tell = (text) => { info.textContent = text; };

  // --- what is drawn: the rows that can be seen
  const box = () => [Math.min(anchor[0], end[0]), Math.max(anchor[0], end[0]), Math.min(anchor[1], end[1]), Math.max(anchor[1], end[1])];
  const fill = (n) => el("tr", { ariaHidden: "true" }, el("td", { colSpan: table.header.length + 1, style: `height:${n * HEIGHT}px;padding:0;border:0` }));
  function draw() {
    const first = Math.max(0, Math.floor(view.scrollTop / HEIGHT) - 5), last = Math.min(rows.length, first + Math.ceil((view.clientHeight || 400) / HEIGHT) + 12), [a, b, c, d] = box();
    body.replaceChildren(...first ? [fill(first)] : [], ...rows.slice(first, last).map((cells, k) => {
      const r = first + k;
      return el("tr", { className: r % 2 ? "other" : "" }, el("th", {}, String(r + 1)), cells.map((t, j) => {
        const fault = wrong.get(`${r} ${j}`) ?? wrong.get(`${r} `), cell = el("td", { title: fault ?? "", className: [table.numbers[j] && "number", fault && "wrong", r >= a && r <= b && j >= c && j <= d && "chosen",
          r === end[0] && j === end[1] && "at"].filter(Boolean).join(" ") }, t);
        [cell.r, cell.c] = [r, j];
        return cell;
      }));
    }), ...last < rows.length ? [fill(rows.length - last)] : []);
  }
  view.onscroll = () => {
    const at = editor && editor.r * HEIGHT - view.scrollTop;
    if (editor && at >= 0 && at < view.clientHeight - HEIGHT) return;        // the field that is open stays; the rows around it are drawn already
    finish();
    draw();
  };

  function go(r, c, extend = false) {
    end = [Math.max(0, Math.min(rows.length - 1, r)), Math.max(0, Math.min(table.header.length - 1, c))];
    if (!extend) anchor = end;
    const top = end[0] * HEIGHT, height = view.clientHeight - 2 * HEIGHT;
    if (top < view.scrollTop) view.scrollTop = top;
    else if (top > view.scrollTop + height) view.scrollTop = top - height;
    draw();
    const cell = view.querySelector(".at"), left = view.querySelector("tbody th")?.offsetWidth ?? 0;
    if (cell && cell.offsetLeft - left < view.scrollLeft) view.scrollLeft = cell.offsetLeft - left;
    else if (cell && cell.offsetLeft + cell.offsetWidth > view.scrollLeft + view.clientWidth) view.scrollLeft = cell.offsetLeft + cell.offsetWidth - view.clientWidth;
  }

  // --- changes of the cells. A step of Undo is the table of before
  function put(at, text) {
    steps.push(rows);
    const lines = new Map();
    for (const [r, c] of at) {
      if (!lines.has(r)) lines.set(r, [...rows[r]]);
      lines.get(r)[c] = text;
      wrong.delete(`${r} ${c}`);
      wrong.delete(`${r} `);
    }
    rows = rows.map((cells, r) => lines.get(r) ?? cells);
    draw();
  }
  function take(next, r = 0, c = 0, step = true) {
    if (step) steps.push(rows);
    rows = next;
    faults([]);
    go(r, c);
  }
  const undo = () => { finish(); if (steps.length) take(steps.pop(), ...end, false); };

  // A field in the cell; a list beside it where the texts are known. text: what was typed to begin, or null for what is there
  function edit(text = null) {
    if (!rows.length || busy) return;
    go(...end);
    const [r, c] = end, cell = view.querySelector(".at"), known = table.choices[c], input = el("input", { value: text ?? rows[r][c], ariaLabel: table.header[c], autocomplete: "off" });
    const pick = known && el("select", { ariaLabel: `Choose: ${table.header[c]}`, tabIndex: -1 }, ["", ...known].map((t) => el("option", { value: t }, t)));
    if (pick) pick.value = known.includes(input.value) ? input.value : "";
    if (pick) pick.onchange = () => { input.value = pick.value; finish(); view.focus(); };
    const place = el("span", { className: "editor" }, input, pick);
    cell.replaceChildren(place);
    editor = { r, c, input };
    input.focus({ preventScroll: true });
    if (text === null) input.select();
    place.addEventListener("focusout", (e) => { if (!place.contains(e.relatedTarget)) finish(); });
    input.onkeydown = (e) => {
      const move = { Enter: [1, 0], Tab: [0, e.shiftKey ? -1 : 1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key];
      e.stopPropagation();
      if (e.key === "Escape") { e.preventDefault(); editor = null; draw(); view.focus(); }
      if (!move) return;
      e.preventDefault();
      finish();
      view.focus();
      go(r + move[0], c + move[1]);
    };
  }
  // A cell in which the user still types gets its text
  function finish() {
    if (!editor) return;
    const { r, c, input } = editor;
    editor = null;
    if (rows[r][c] !== input.value) put([[r, c]], input.value);
    else draw();
  }

  // --- mouse and keys
  const cellAt = (e) => { const cell = (e.type === "pointermove" ? document.elementFromPoint(e.clientX, e.clientY) : e.target)?.closest?.("td"); return cell && view.contains(cell) && cell.r !== undefined ? cell : null; };
  view.addEventListener("pointerdown", (e) => {
    const cell = cellAt(e);
    if (!cell || e.target.closest(".editor")) return;
    const again = e.pointerType !== "mouse" && end[0] === cell.r && end[1] === cell.c;
    finish();
    if (e.pointerType === "mouse") e.preventDefault();         // no text is marked while the mouse chooses cells
    view.focus({ preventScroll: true });
    go(cell.r, cell.c, e.shiftKey);
    if (again) view.addEventListener("click", () => edit(), { once: true });
    if (e.pointerType !== "mouse") return;
    const drag = (m) => { const to = cellAt(m); if (to && (to.r !== end[0] || to.c !== end[1])) go(to.r, to.c, true); };
    addEventListener("pointermove", drag);
    addEventListener("pointerup", () => removeEventListener("pointermove", drag), { once: true });
  });
  view.addEventListener("dblclick", (e) => { if (cellAt(e) && !e.target.closest(".editor")) edit(); });
  view.addEventListener("keydown", (e) => {
    if (e.target !== view) return;
    const [r, c] = end, page = Math.max(1, Math.floor(view.clientHeight / HEIGHT) - 2), ctrl = e.ctrlKey || e.metaKey;
    const to = { ArrowDown: [ctrl ? rows.length : r + 1, c], ArrowUp: [ctrl ? 0 : r - 1, c], ArrowLeft: [r, ctrl ? 0 : c - 1], ArrowRight: [r, ctrl ? 99 : c + 1], PageDown: [r + page, c], PageUp: [r - page, c],
      Home: [ctrl ? 0 : r, 0], End: [ctrl ? rows.length : r, 99] }[e.key];
    if (to) go(...to, e.shiftKey);
    else if (ctrl && e.key.toLowerCase() === "z") undo();
    else if (ctrl && e.key.toLowerCase() === "a") { anchor = [0, 0]; end = [rows.length - 1, table.header.length - 1]; draw(); }
    else if (e.key === "Delete" || e.key === "Backspace") clear();
    else if (e.key === "Enter" || e.key === "F2") edit();
    else if (e.key.length === 1 && !ctrl && !e.altKey) edit(e.key);
    else return;
    e.preventDefault();
  });
  function clear() {
    const [a, b, c, d] = box();
    if (rows.length) put(Array.from({ length: b - a + 1 }, (_, r) => Array.from({ length: d - c + 1 }, (_x, k) => [a + r, c + k])).flat(), "");
  }
  view.addEventListener("copy", (e) => {
    if (e.target !== view && editor) return;
    const [a, b, c, d] = box();
    e.preventDefault();
    e.clipboardData.setData("text/plain", toClipboard(rows.slice(a, b + 1).map((r) => r.slice(c, d + 1))));
  });
  view.addEventListener("paste", (e) => {
    if (editor) return;
    e.preventDefault();
    const [a, , c] = box();
    pasted(e.clipboardData.getData("text/plain"), a, c);
  });

  // --- questions to Python, one after the other. null: it could not
  async function talk(text, call, ...args) {
    if (busy) return null;
    busy = true;
    tell(text);
    try {
      const answer = await ask(call, ...args);
      if (!answer.error) return answer;
      tell(`${answer.error}.`);
    } catch (error) {
      tell(error.message);
    } finally {
      busy = false;
    }
    return null;
  }
  const words = (n, text) => `${n} ${text}${n === 1 ? "" : "s"}`;

  async function load(said = "") {
    const answer = await talk("Reading the table…", "table_cells", name, sign);
    if (!answer) return;
    table = answer;
    rows = loaded = answer.rows;
    steps = [];
    if (!tables.options.length) tables.append(...answer.tables.map((t) => el("option", { value: t }, t)));
    tables.value = name;
    head.replaceChildren(el("tr", {}, el("th"), answer.header.map((t) => el("th", {}, t))));
    columns.replaceChildren(...[String(rows.length).length + 2, ...answer.header.map((t, k) => Math.min(40, rows.reduce((w, r) => Math.max(w, r[k].length), t.length)) + (answer.choices[k] ? 6 : 4))]
      .map((w) => el("col", { style: `width:${w}ch` })));
    view.scrollTop = view.scrollLeft = 0;
    faults([]);
    go(0, 0);
    view.focus();
    tell(`${said}${words(rows.length, "row")}`);
  }

  async function pasted(text, r, c) {
    const answer = await talk("Pasting…", "table_paste", name, JSON.stringify(rows), text, r, c);
    if (!answer) return;
    take(answer.rows, Math.max(r, 0), c);
    tell(r < 0 ? `${words(rows.length, "row")} from the clipboard, ${loaded.length} in the model. Check shows what is wrong, Apply what would change.` : words(rows.length, "row"));
  }

  const edited = () => !same(rows.filter((r) => !blank(r)), loaded);
  async function leave() {
    finish();
    return !edited() || Boolean(await question(title, `The changes in the table '${name}' were not applied. Discard them?`, [["Yes", true, true], ["No", false]]));
  }

  // --- check and apply
  function faults(found) {
    wrong = new Map();
    for (const [r, c, text] of found) if (r !== null && !wrong.has(`${r} ${c ?? ""}`)) wrong.set(`${r} ${c ?? ""}`, text);
    list.replaceChildren(...found.map(([r, c, text]) => el("li", {}, el("button", { type: "button", onclick: () => { if (r !== null && r < rows.length) { go(r, c ?? 0); view.focus(); } } }, r === null ? text : `Row ${r + 1}: ${text}`))));
    list.hidden = !found.length;
  }
  async function check() {
    finish();
    const c = await talk("Checking…", "table_check", name, JSON.stringify(rows), sign);
    if (!c) return null;
    faults(c.faults);
    draw();
    if (c.faults.length) {
      tell(`${words(c.faults.length, "fault")}. The model was not changed.`);
      if (c.faults[0][0] !== null) go(c.faults[0][0], c.faults[0][1] ?? 0);
      return null;
    }
    tell(`Nothing is wrong. ${c.count ? "Apply shows the changes first." : "The table changes nothing in the model."}`);
    return c;
  }
  // What the table would change in the model, before it does
  const agreed = (c) => new Promise((resolve) => {
    let yes = false;
    const notes = [...(c.lines > MOST ? [`The list shows ${MOST} of ${c.lines} rows.`] : []), ...c.problems.slice(0, 8),
      ...(c.problems.length > 8 ? [`${c.problems.length - 8} more; Analyze > Check Model shows all of them.`] : []), ...(analysed() ? ["The analysis results will be deleted."] : [])];
    showWindow("Changes of the Model", [
      el("p", {}, `${words(c.count, "change")}`, c.deleted ? [", ", el("b", {}, `${c.deleted} of them delete something`)] : null, ". Edit > Undo takes all of them back in one step."),
      el("div", { className: "scroll" }, el("table", {}, el("tr", {}, ["Action", "What", "Names", "Values"].map((t) => el("th", {}, t))),
        c.changes.slice(0, MOST).map(([action, what, names, text, gone]) => el("tr", { className: gone ? "gone" : "" }, [action, what, names, text].map((t) => el("td", {}, t)))))),
      ...notes.map((t) => el("p", { className: "hint" }, t))],
    [["Change the Model", () => { yes = true; }, !c.deleted], ["Cancel", null, Boolean(c.deleted)]], { modal: true, resize: true, ended: () => resolve(yes) });
  });
  async function apply() {
    const c = await check();
    if (!c?.count) return;
    if (!(await agreed(c))) return void tell("The model was not changed.");
    if (!(await permit())) return void tell("The model is locked and was not changed.");
    const answer = await talk("Changing the model…", "table_apply", name, JSON.stringify(selection()));
    if (!answer) return;
    await done(answer);
    await load(`The model was changed: ${words(c.count, "change")}. `);
  }

  // --- the window
  tables.onchange = async () => {
    const wanted = tables.value;
    if (await leave()) { name = wanted; await load(); } else tables.value = name;
  };
  decimal.onchange = () => {
    finish();
    const [old, now] = [sign, decimal.value], swap = (all) => all.map((r) => r.map((t, k) => (table.numbers[k] ? t.replaceAll(old, now) : t)));
    sign = now;
    loaded = swap(loaded);
    steps = steps.map(swap);
    take(swap(rows), ...end, false);
  };
  const command = (text, tip, run) => el("button", { type: "button", title: tip, onclick: async () => { finish(); if (!busy) await run(); } }, text);
  const bar = [
    command("Copy Table", "The whole table with its header, to paste into Excel", async () => {
      try {
        await navigator.clipboard.writeText(toClipboard([table.header, ...rows]));
        tell(`Copied ${words(rows.length, "row")} with their header, ready to paste into Excel`);
      } catch { tell("The browser does not let the page write to the clipboard. Click a cell, then press Ctrl+A and Ctrl+C."); }
    }),
    command("Paste Whole Table", "Replace all rows by a table copied in Excel together with its header", async () => {
      const text = await navigator.clipboard.readText().catch(() => null);
      if (text !== null) return pasted(text, -1, 0);
      const field = el("textarea", { rows: 8, ariaLabel: "The copied table" });        // the browser did not give the clipboard
      showWindow("Paste Whole Table", [el("p", {}, "Press Ctrl+V in this field. The first row must have the column names."), field], [["Paste", () => { pasted(field.value, -1, 0); }, true], ["Cancel", null]], { modal: true });
      return field.focus();
    }),
    command("Add Row", "An empty row at the end", () => take([...rows, table.header.map(() => "")], rows.length)),
    command("Delete Rows", "The rows with selected cells", () => { const [a, b] = box(); if (rows.length) take([...rows.slice(0, a), ...rows.slice(b + 1)], a); }),
    command("Undo", "The last change in this table (Ctrl+Z)", undo),
    command("Reload", "The table as the model is now", async () => { if (await leave()) await load(); }),
  ];
  const first = await ask("table_cells", "Nodes", sign);
  name = first.tables[0];
  showWindow(EDIT, [el("div", { className: "row" }, row("Table", tables), row("Decimal separator", decimal)), el("div", { className: "row" }, bar), view, list, info, el("p", { className: "hint" }, HINT)],
    [["Check", () => { check(); return false; }], ["Apply...", () => { apply(); return false; }], ["Close", null]], { modal: true, resize: true, entered: () => false, leave });
  await load();
}
