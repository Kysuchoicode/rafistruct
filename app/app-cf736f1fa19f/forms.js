// The windows that ask for data (ROADMAP 19): draws the parts that forms.py describes and gives back what the user typed.
import { choice, closeWindow, el, group, radio, row, showWindow, windowOf } from "./ui.js";

const FIELDS = ["text", "number", "choice", "radio", "check", "list", "checks", "table", "color", "hidden"];

// Options > Show Tool Tips In Forms
export const help = { on: true };
const tipOf = (part) => (help.on && part.tip) || "";

// every part of a form, also those inside others
function* all(parts) {
  for (const p of parts) {
    yield p;
    if (p.items) yield* all(p.items);
    if (p.rows) for (const [, items] of p.rows) yield* all(items);
  }
}

// The same form but for values, texts and grey suggestions: then the fields stay, with the cursor of the user in them
const shape = (content) => JSON.stringify(content, (key, value) => (key === "value" || key === "placeholder" ? undefined : value && value.kind === "pre" ? { kind: "pre" } : value));

// A table of texts and choices, one row under the other. Columns: {label, options, number, live, fixed: a text that stays, hidden: a value without a field}
function tableOf(part, live) {
  const { columns } = part, body = el("tbody"), lines = [];
  const values = () => lines.map(({ cells }) => cells.map((read) => read()));
  const add = (start) => {
    const cells = [], places = [];
    columns.forEach((c, k) => {
      if (c.hidden || c.fixed) cells.push(() => start[k]);
      if (c.hidden) return;
      if (c.fixed) return void places.push(el("th", {}, start[k]));
      const field = c.options ? choice("", c.options.map((o) => [o, o]), start[k]) : el("input", { value: start[k], inputMode: c.number ? "decimal" : "text" });
      field.ariaLabel = c.label;
      field.title = tipOf(c);
      if (c.live) field.addEventListener("change", live);
      cells.push(() => field.value);
      places.push(el("td", {}, field));
    });
    const line = { cells, row: el("tr", {}, places) };
    if (part.add) line.row.append(el("td", {}, el("button", { type: "button", className: "close", title: "Delete this line", ariaLabel: "Delete this line",
      onclick: () => { if (lines.length > 1) { lines.splice(lines.indexOf(line), 1); line.row.remove(); } } }, "×")));
    lines.push(line);
    body.append(line.row);
  };
  const write = (rows) => { lines.length = 0; body.replaceChildren(); rows.forEach(add); };
  write(part.value);
  // what a new line starts with: the next grid line at the last distance, a segment from where the last one ends, a name that is not there yet
  const next = () => {
    const rows = values();
    if (part.next === "segment") return [rows.at(-1)[1], rows.at(-1)[1], "1", ...columns.slice(3).map((c) => c.options[0])];
    if (part.next === "step") {
      const [a, b] = rows.slice(-2).map((r) => Number(r[1].replace(",", "."))), at = rows.length < 2 ? a + 3 : b + (b - a);
      return ["", Number.isFinite(at) ? String(Number(at.toPrecision(6))) : ""];
    }
    if (part.next !== "name") return part.new;
    let k = rows.length + 1;
    while (rows.some(([n]) => n === `${part.new[0]}${k}`)) k += 1;
    return [`${part.new[0]}${k}`, ...part.new.slice(1)];
  };
  const button = part.add && el("button", { type: "button", onclick: () => { add(next()); body.lastChild.querySelector("input, select").focus(); body.lastChild.scrollIntoView({ block: "nearest" }); } }, part.add);
  const heads = columns.filter((c) => !c.hidden).map((c) => el("th", { title: tipOf(c) }, c.label));
  const box = el("div", { className: "table" }, el("div", { className: "scroll" }, el("table", {}, el("thead", {}, el("tr", {}, heads, part.add ? el("th") : null)), body)), button);
  // columns of a spreadsheet take the place of all lines
  if (part.paste) box.addEventListener("paste", (e) => {
    const rows = e.clipboardData.getData("text").split(/\r?\n/).filter((t) => t.trim()).map((t) => t.trim().split(/[\t; ]+/));
    if (rows.length < 2 && (rows[0]?.length ?? 0) < 2) return;
    e.preventDefault();
    write(rows.map((r) => columns.map((_, k) => r[k] ?? "")));
  });
  return { box, values, write };
}

class Drawn {
  // live(name): a live field was changed
  constructor(content, live) {
    Object.assign(this, { content, live, fields: new Map(), texts: [] });
    this.element = el("div", { className: "form" }, content.map((p) => this.part(p)));
  }

  part(p) {
    const inside = () => p.items.map((i) => this.part(i));
    const field = (control, read, write, event = "change") => {
      this.fields.set(p.name, { control, read, write });
      Object.assign(control, { title: tipOf(p) });
      if (p.off) control.disabled = true;
      if (p.live) control.addEventListener(event, () => this.live(p.name, control));
      return control;
    };
    const named = (control) => (p.label ? Object.assign(row(p.label, control), { title: tipOf(p) }) : control);
    // tips: {value: text} of the choices
    const tipped = (box) => { if (help.on && p.tips) for (const i of box.querySelectorAll("input")) if (p.tips[i.value]) i.closest("label").title = p.tips[i.value]; return box; };
    switch (p.kind) {
      case "text": case "number": {
        const i = el("input", { name: p.name, value: p.value, placeholder: p.placeholder ?? "", inputMode: p.kind === "number" ? "decimal" : "text", autocomplete: "off", className: p.wide || (p.placeholder ?? "").length > 20 ? "wide" : "" });
        return named(field(i, () => i.value, (v) => { i.value = v; }, "input"));
      }
      case "choice": { const s = choice(p.name, p.options, p.value); return named(field(s, () => s.value, (v) => { s.value = v; })); }
      case "list": {
        const wanted = [].concat(p.value), s = el("select", { name: p.name, size: p.size ?? (p.multiple ? 14 : p.options.length), multiple: Boolean(p.multiple) },
          p.options.map(([v, text]) => el("option", { value: v, selected: wanted.includes(v) }, text)));
        if (!p.multiple) s.ondblclick = () => s.form.requestSubmit();
        return field(s, () => (p.multiple ? [...s.selectedOptions].map((o) => o.value) : s.value), () => {});
      }
      case "check": {
        const c = el("input", { type: "checkbox", name: p.name, checked: p.value });
        // neither on nor off: the chosen objects differ, and each keeps its own
        const write = (v) => { c.checked = Boolean(v); c.indeterminate = v === null; };
        write(p.value);
        field(c, () => (c.indeterminate ? null : c.checked), write);
        return el("label", { className: "check", title: tipOf(p) }, c, p.label);
      }
      case "checks": {
        // a list with a box for each line; a line without a value is a title
        const box = el("div", { className: "checks", role: "group", ariaLabel: p.label }, p.options.map(([v, text]) => (v === null ? el("b", {}, text)
          : el("label", { className: "check" }, el("input", { type: "checkbox", value: v, checked: p.value.includes(v), disabled: Boolean(p.off) }), text))));
        const all = () => [...box.querySelectorAll("input")];
        this.fields.set(p.name, { control: box, read: () => all().filter((c) => c.checked).map((c) => c.value), write: (v) => all().forEach((c) => { c.checked = v.includes(c.value); }) });
        return el("div", { className: "column", title: tipOf(p) }, el("span", {}, p.label), tipped(box));
      }
      case "radio": {
        // the circles of one choice can stand in several groups
        const box = tipped(el("div", { className: "column" }, radio(p.name, p.options, p.value))), all = () => [...this.element.querySelectorAll(`input[name="${p.name}"]`)];
        return field(box, () => all().find((r) => r.checked)?.value ?? p.value, (v) => all().forEach((r) => { r.checked = r.value === v; }));
      }
      case "table": {
        const t = tableOf(p, () => this.live(p.name, t.box));
        this.fields.set(p.name, { control: t.box, read: t.values, write: (v) => { if (JSON.stringify(v) !== JSON.stringify(t.values())) t.write(v); } });
        return t.box;
      }
      case "color": {
        // automatic: the words for a colour that the program chooses, as long as the user has not chosen one
        let now = p.value;
        const i = el("input", { type: "color", name: p.name, ariaLabel: p.label }), words = el("small", {}), box = el("span", { className: "swatch" }, words, i);
        const write = (v) => { now = v; i.value = v || "#ffffff"; words.textContent = v ? "" : p.automatic; };
        write(p.value);
        i.addEventListener("input", () => { now = i.value.toUpperCase(); words.textContent = ""; });
        field(i, () => now, write);
        return named(box);
      }
      case "hidden": this.fields.set(p.name, { control: null, read: () => p.value, write: (v) => { p.value = v; } }); return null;
      case "group": return Object.assign(group(p.title, ...inside()), { className: p.long ? "long" : "" });
      case "columns": return el("div", { className: "columns" }, ...inside());
      case "fields": return el("div", { className: "fields" }, ...inside());
      case "row": return el("div", { className: "row" }, p.label, ...inside());
      case "matrix": return el("table", { className: "matrix" }, el("tr", {}, el("th"), p.heads.map((h) => el("th", {}, h))),
        p.rows.map(([label, items]) => el("tr", {}, el("th", {}, label), items.map((i) => el("td", {}, this.part(i))))));
      case "button": return el("button", { type: "button", disabled: Boolean(p.off), onclick: (e) => { this.write(p.set); if (p.live) this.live(p.live, e.target); } }, p.text);
      case "pre": { const e = el("pre", {}, p.text); this.texts.push(e); return e; }
      case "note": return el("p", { className: "hint" }, p.text);
      default: throw new Error(`unknown part of a form: ${p.kind}`);
    }
  }

  read() {
    return Object.fromEntries([...this.fields].map(([name, f]) => [name, f.read()]));
  }

  write(values) {
    for (const [name, v] of Object.entries(values)) this.fields.get(name)?.write(v);
  }

  // Take over the new content without drawing the fields again. false: it has other fields
  take(content, except) {
    if (shape(content) !== shape(this.content)) return false;
    const parts = [...all(content)];
    for (const p of parts.filter((x) => FIELDS.includes(x.kind))) {
      const f = this.fields.get(p.name);
      if (p.kind === "text" || p.kind === "number") f.control.placeholder = p.placeholder ?? "";
      if (p.name !== except && p.kind !== "list" && JSON.stringify(f.read()) !== JSON.stringify(p.value)) f.write(p.value);
    }
    parts.filter((p) => p.kind === "pre").forEach((p, k) => { this.texts[k].textContent = p.text; });
    this.content = content;
    return true;
  }
}

// ask(call, ...) is a question to engine.py, done(answer) gets what OK returned. permit(): may the model be changed?
export async function openForm({ ask, name, args = {}, selection, done, permit = null }) {
  const question = (call, values, ...more) => ask(call, name, JSON.stringify(args), JSON.stringify(selection()), JSON.stringify(values), ...more);
  const first = await question("form", {});
  if (first.error) throw new Error(first.error);
  let { values } = first, drawn, closed = false, sending = false;
  const place = el("div"), message = el("p", { className: "bad", role: "alert", hidden: true });
  const say = (text) => { message.textContent = text; message.hidden = !text; };
  const now = () => (values = { ...values, ...drawn.read() });
  const live = async (field, control) => {
    say("");
    const sent = now(), typing = control.matches("input:not([type=checkbox], [type=color])"), fields = [...place.querySelectorAll("input, select, button")].filter((f) => !f.disabled);
    // another choice can bring other fields: nothing can be typed until they are there
    if (!typing && !control.multiple) fields.forEach((f) => { f.disabled = true; });
    let answer;
    try {
      answer = await question("form", sent, field);
    } catch (error) {
      answer = { error: error.message };
    }
    fields.forEach((f) => { f.disabled = false; });
    if (closed) return;
    if (answer.error) { say(`${answer.error}.`); return; }
    if (JSON.stringify(drawn.read()) !== JSON.stringify(Object.fromEntries([...drawn.fields.keys()].map((k) => [k, sent[k]])))) return;      // typed on: the next answer is on its way
    values = { ...sent, ...answer.values };
    if (!drawn.take(answer.content, typing ? field : null)) draw(answer.content);
    if (!typing) (place.querySelector(`[name="${field}"]:checked`) ?? place.querySelector(`[name="${field}"]`))?.focus();
  };
  const draw = (content) => {
    const at = document.activeElement?.name, cursor = at && place.contains(document.activeElement) ? document.activeElement.selectionStart : null;
    drawn = new Drawn(content, live);
    place.replaceChildren(drawn.element);
    const again = at ? place.querySelector(`[name="${at}"]:checked`) ?? place.querySelector(`[name="${at}"]`) : null;
    if (!again) return;
    again.focus();
    if (typeof cursor === "number") again.setSelectionRange?.(cursor, cursor);
  };
  draw(first.content);
  const ok = async () => {
    if (sending) return;
    sending = true;
    try {
      const answer = !permit || await permit() ? await question("form_ok", now()) : { error: "The model is locked and was not changed" };
      if (closed) return;
      if (answer.error) say(`${answer.error}.`);
      else {
        closed = true;
        closeWindow(first.title);
        done(answer);
      }
    } catch (error) {
      say(error.message);
    }
    sending = false;
  };
  showWindow(first.title, [place, message], [[first.ok, () => { ok(); return false; }, true], ["Cancel", null]], { modal: true, ended: () => { closed = true; } });
}

// The list of the materials, sections, ...: open(form, args, done) opens a form, remove(kind, name) deletes and gives an error text or nothing
export async function definitionList({ ask, kind, open, remove }) {
  let data = await ask("definitions", kind), last = null;
  const list = el("select", { size: 14, ariaLabel: data.title }), detail = el("pre", { className: "detail" }), message = el("p", { className: "bad", role: "alert", hidden: true });
  const show = () => { detail.textContent = data.items.find(([n]) => n === list.value)?.[1] ?? ""; message.hidden = true; last = list.value; };
  const fill = (chosen) => {
    list.replaceChildren(...data.items.map(([n]) => el("option", { value: n }, n)));
    list.value = data.items.some(([n]) => n === chosen) ? chosen : data.items[0]?.[0] ?? "";
    show();
  };
  const again = async () => {
    const before = new Set(data.items.map(([n]) => n));
    data = await ask("definitions", kind);
    if (windowOf(data.title)) fill(data.items.map(([n]) => n).filter((n) => !before.has(n)).at(-1) ?? last);      // the new one
  };
  const say = (text) => { message.textContent = text; message.hidden = !text; };
  const act = (form, args) => async () => {
    try {
      await open(form, { ...args(), list: kind }, again);
    } catch (error) {
      say(error.message);
    }
  };
  const modify = () => list.value && act(data.form, () => ({ old: list.value }))();
  // property sets: one list for each kind; joint constraints: what Add New makes
  const other = data.same.length ? choice("kind", data.same, kind) : null, made = data.kinds.length ? choice("made", data.kinds, data.kinds[0][0]) : null;
  if (other) other.onchange = async () => { kind = other.value; data = await ask("definitions", kind); fill(null); };
  const button = (text, run) => el("button", { type: "button", onclick: run }, text);
  list.onchange = show;
  list.ondblclick = modify;
  fill(null);
  const content = el("div", { className: "definitions" }, list, el("div", { className: "column" }, other, made, button("Add New...", act(data.form, () => (made ? { kind: made.value } : {}))),
    data.more.map(([text, form]) => button(text, act(form, () => ({})))), button("Modify...", modify),
    button("Copy...", () => list.value && act(data.form, () => ({ old: list.value, copy: true }))()),
    button("Delete", async () => { if (list.value) { const text = await remove(kind, list.value); if (text) say(`${text}.`); else await again(); } }), detail));
  showWindow(data.title, [content, message], [["Close", null, true]], { modal: true });
}
