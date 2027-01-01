// The windows that ask for data (ROADMAP 19): draws the parts that forms.py describes and gives back what the user typed.
import { choice, closeWindow, el, group, row, showWindow, windowOf } from "./ui.js";

const FIELDS = ["text", "number", "choice", "check", "list", "table", "hidden"];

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

// A table of texts and choices, one row under the other
function tableOf(part, changed) {
  const { columns } = part, body = el("tbody");
  const values = () => [...body.rows].map((r) => [...r.querySelectorAll("input, select")].map((i) => i.value));
  const add = (values) => {
    const remove = el("button", { type: "button", className: "close", title: "Delete this line", ariaLabel: "Delete this line", onclick: () => { if (body.rows.length > 1) { line.remove(); changed(); } } }, "×");
    const line = el("tr", {}, columns.map((c, k) => el("td", {}, c.options ? choice("", c.options.map((o) => [o, o]), values[k])
      : el("input", { value: values[k], inputMode: c.number ? "decimal" : "text", ariaLabel: c.label }))), el("td", {}, remove));
    body.append(line);
  };
  part.value.forEach(add);
  // what a new line starts with: the next grid line at the last distance, or a segment from where the last one ends
  const next = () => {
    const rows = values();
    if (part.next === "segment") return [rows.at(-1)[1], rows.at(-1)[1], "1", ...columns.slice(3).map((c) => c.options[0])];
    const [a, b] = rows.slice(-2).map((r) => Number(r[1].replace(",", ".")));
    const at = rows.length < 2 ? a + 3 : b + (b - a);
    return ["", Number.isFinite(at) ? String(Number(at.toPrecision(6))) : ""];
  };
  const button = el("button", { type: "button", onclick: () => { add(next()); body.lastChild.querySelector("input, select").focus(); body.lastChild.scrollIntoView({ block: "nearest" }); } }, part.add);
  const box = el("div", { className: "table" }, el("div", { className: "scroll" }, el("table", {}, el("thead", {}, el("tr", {}, columns.map((c) => el("th", {}, c.label)), el("th"))), body)), button);
  return { box, values };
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
      Object.assign(control, { title: p.tip ?? "" });
      if (p.live) control.addEventListener(event, () => this.live(p.name, control));
      return control;
    };
    const named = (control) => (p.label ? row(p.label, control) : control);
    switch (p.kind) {
      case "text": case "number": {
        const i = el("input", { name: p.name, value: p.value, placeholder: p.placeholder ?? "", inputMode: p.kind === "number" ? "decimal" : "text", autocomplete: "off" });
        return named(field(i, () => i.value, (v) => { i.value = v; }, "input"));
      }
      case "choice": { const s = choice(p.name, p.options, p.value); return named(field(s, () => s.value, (v) => { s.value = v; })); }
      case "list": {
        const wanted = [].concat(p.value), s = el("select", { name: p.name, size: p.multiple ? 14 : p.options.length, multiple: Boolean(p.multiple) },
          p.options.map(([v, text]) => el("option", { value: v, selected: wanted.includes(v) }, text)));
        if (!p.multiple) s.ondblclick = () => s.form.requestSubmit();
        return field(s, () => (p.multiple ? [...s.selectedOptions].map((o) => o.value) : s.value), () => {});
      }
      case "check": {
        const c = el("input", { type: "checkbox", name: p.name, checked: p.value });
        field(c, () => c.checked, (v) => { c.checked = v; });
        return el("label", { className: "check", title: p.tip ?? "" }, c, p.label);
      }
      case "table": { const t = tableOf(p, () => {}); this.fields.set(p.name, { control: t.box, read: t.values, write: () => {} }); return t.box; }
      case "hidden": this.fields.set(p.name, { control: null, read: () => p.value, write: (v) => { p.value = v; } }); return null;
      case "group": return group(p.title, ...inside());
      case "columns": return el("div", { className: "columns" }, ...inside());
      case "fields": return el("div", { className: "fields" }, ...inside());
      case "row": return el("div", { className: "row" }, p.label, ...inside());
      case "matrix": return el("table", { className: "matrix" }, el("tr", {}, el("th"), p.heads.map((h) => el("th", {}, h))),
        p.rows.map(([label, items]) => el("tr", {}, el("th", {}, label), items.map((i) => el("td", {}, this.part(i))))));
      case "button": return el("button", { type: "button", onclick: () => this.write(p.set) }, p.text);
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
      if (p.name !== except && p.kind !== "table" && p.kind !== "list" && f.read() !== p.value) f.write(p.value);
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
    const sent = now(), typing = control.matches("input:not([type=checkbox])"), fields = [...place.querySelectorAll("input, select, button")];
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
    if (!typing) place.querySelector(`[name="${field}"]`)?.focus();
  };
  const draw = (content) => {
    const at = document.activeElement?.name, cursor = at && place.contains(document.activeElement) ? document.activeElement.selectionStart : null;
    drawn = new Drawn(content, live);
    place.replaceChildren(drawn.element);
    const again = at ? place.querySelector(`[name="${at}"]`) : null;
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

// The list of the materials, sections, ...: open(form, args, done) opens a form, remove(name) deletes and gives an error text or nothing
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
      await open(form, args(), again);
    } catch (error) {
      say(error.message);
    }
  };
  const modify = () => list.value && act(data.form, () => ({ old: list.value }))();
  const button = (text, run) => el("button", { type: "button", onclick: run }, text);
  list.onchange = show;
  list.ondblclick = modify;
  fill(null);
  const content = el("div", { className: "definitions" }, list, el("div", { className: "column" }, button("Add New...", act(data.form, () => ({}))),
    data.more.map(([text, form]) => button(text, act(form, () => ({})))), button("Modify...", modify),
    button("Copy...", () => list.value && act(data.form, () => ({ old: list.value, copy: true }))()),
    button("Delete", async () => { if (list.value) { const text = await remove(list.value); if (text) say(`${text}.`); else await again(); } }), detail));
  showWindow(data.title, [content, message], [["Close", null, true]], { modal: true });
}
