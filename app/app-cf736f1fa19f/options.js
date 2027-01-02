// Options, saved views and the property window (ROADMAP 19.5): the windows that are not a form of forms_options.py. What they show and do comes from engine.py.
import { help } from "./forms.js";
import { choice, el, group, popupUnder, question, row, showWindow, windowOf } from "./ui.js";

// --- what the browser keeps for the user
export const keep = (name, value) => { try { localStorage.setItem(`rafistruct.${name}`, value); } catch { /* not kept after this visit */ } };
export const kept = (name) => { try { return localStorage.getItem(`rafistruct.${name}`) ?? ""; } catch { return ""; } };

// --- units: the menu at the lower right. change([units, temperature])
export async function unitsMenu({ ask, commands, button, change, declare }) {
  const systems = await ask("unit_systems");
  if (!systems.length) return declare();
  return popupUnder(button, commands.menu(systems.map(([units, text, on]) => ({ text, on, run: () => change(units) }))));
}

// --- Show Named View. view(): the active window; shown(view): after it has changed
export async function namedViews({ ask, title, view, changed, shown }) {
  let names = await ask("saved_views");
  const name = "Show Named View", list = el("select", { size: 8, ariaLabel: "Saved views" }), message = el("p", { className: "bad", role: "alert", hidden: true });
  const say = (text) => { message.textContent = text; message.hidden = !text; };
  const typed = el("input", { name: "name", placeholder: "Name for the view of the active window", ariaLabel: "Name", className: "wide" });
  const fill = (chosen = names[0]) => {
    list.replaceChildren(...names.map((n) => el("option", { value: n, selected: n === chosen }, n)));
    for (const b of [show, remove]) b.disabled = !names.length;
  };
  const showIt = async () => {
    if (!list.value) return;
    const saved = await ask("saved_view", list.value);
    if (saved.error) { say(`${saved.error}.`); return; }
    view().showSaved(saved);
    shown(view());
    windowOf(name).querySelector(".close").click();
  };
  const show = el("button", { type: "button", onclick: showIt }, "Show");
  const remove = el("button", { type: "button", onclick: async () => { names = await ask("delete_view", list.value); changed(); fill(); } }, "Delete");
  const save = async () => {
    const wanted = typed.value.trim();
    if (!wanted) return say("Type a name for the view.");
    if (names.includes(wanted) && !(await question(title, `Replace the saved view '${wanted}'?`, [["Yes", true], ["No", false, true]]))) return undefined;
    say("");
    names = await ask("save_view", wanted, JSON.stringify(view().seen_now));
    changed();
    typed.value = "";
    return fill(wanted);
  };
  list.ondblclick = showIt;
  fill();
  const hint = "A named view keeps the direction, zoom, plane, limits and display options of a window. It is stored in the model file. Results and objects hidden by Remove Selection from "
    + "View are not part of it.";
  showWindow(name, [el("div", { className: "column" }, list, el("div", { className: "row" }, show, remove), el("div", { className: "row" }, typed, el("button", { type: "submit", className: "main" }, "Save View"))),
    message, el("p", { className: "hint" }, hint)], [["Close", null]], { modal: true, entered: () => { save().catch((error) => say(error.message)); return false; } });
  typed.focus();
}

// --- tool tips of a window that the page makes itself; its name: the class of the same window in the desktop program
const known = new Map();
export async function addTips(ask, name, box) {
  if (!help.on) return;
  const labels = [...box.querySelectorAll("label, legend, button, span.label, th")].map((e) => [e, [...e.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.data).join(" ").trim()]).filter(([, t]) => t);
  const key = (text) => `${name} ${text}`, missing = [...new Set(labels.map(([, t]) => t))].filter((t) => !known.has(key(t)));
  if (missing.length) (await ask("tips", name, JSON.stringify(missing))).forEach((t, k) => known.set(key(missing[k]), t));
  for (const [e, text] of labels) e.title ||= known.get(key(text));
}

// --- Show Floating Property Window. change(what, values): a name of CHANGES in engine.py; a field in which the objects differ is empty or half ticked
const DIFFERENT = "different", DOFS = ["UX", "UY", "UZ", "RX", "RY", "RZ"], FORCES = ["P", "V2", "V3", "T", "M2", "M3"];

export class Properties {
  constructor({ element, ask, title, change, selection, say }) {
    Object.assign(this, { element, ask, title, change, selection, say });
  }

  // The values of the selection as they are in the model
  async show() {
    if (this.element.hidden) return;
    const number = (this.asked = (this.asked ?? 0) + 1), data = await this.ask("properties", JSON.stringify(this.selection()));
    if (number !== this.asked) return;                      // the selection has changed since
    const kinds = Object.entries(data.kinds), box = this.element.lastElementChild;
    box.replaceChildren(...(kinds.length ? kinds.map(([kind, values]) => group(values.title, values.text ? el("p", {}, values.text) : null, ...this[`_${kind}`](values, data)))
      : [el("p", {}, "Nothing is selected. Click an object in a view to see and change its properties here.")]));
    await addTips(this.ask, "PropertiesPanel", box);
  }

  async _do(what, values) {
    await this.change(what, values);
    await this.show();                                      // also after a change that was refused
  }

  _choice(label, names, value, done) {
    const field = choice("", [...(value === null ? [["", DIFFERENT]] : []), ...names.map((n) => [n, n])], value ?? "");
    field.onchange = () => done(field.value);
    return row(label, field);
  }

  _angle(kind, value) {
    const field = el("input", { value: value === null ? "" : String(value), placeholder: DIFFERENT, inputMode: "decimal" });
    field.onchange = () => this._do("set_angle", { kind, value: field.value });
    field.onkeydown = (e) => { if (e.key === "Enter") field.blur(); };
    return row("Angle (degrees)", field);
  }

  // Half ticked where the objects differ; a click then ticks it for all
  _flag(text, value, done) {
    const box = el("input", { type: "checkbox", checked: value === true, indeterminate: value === null, ariaLabel: text });
    box.onclick = () => done(value !== true);
    return box;
  }

  async _material(kind, value) {
    const shared = await this.ask("shared_sections", kind, value, JSON.stringify(this.selection()));
    if (shared.error) this.say(shared.error);
    let only = false;
    if (shared.text) only = await question(this.title, shared.text, [[`Only the Selected (${shared.count}), New Section`, true, true], ["All With This Section", false], ["Cancel", null]]);
    if (shared.error || only === null) return this.show();
    return this._do("set_material", { kind, value, only });
  }

  _node({ restraint }, { restraints }) {
    return [el("span", { className: "label" }, "Restraints"),
      el("div", { className: "flags" }, DOFS.map((name, k) => el("label", { className: "check" }, this._flag(name, restraint[k], (on) => this._do("restraint_flag", { k, on })), name))),
      el("div", { className: "row" }, Object.entries(restraints).map(([name, value]) => el("button", { type: "button", onclick: () => this._do("set_restraint", { value }) }, name)))];
  }

  _frame({ section, material, varies, angle, release_i: i, release_j: j }, { choices }) {
    const materials = this._choice("Material", choices.material, material, (value) => this._material("frame", value));
    materials.querySelector("select").disabled = varies;
    const flag = (field, values, k) => el("td", {}, this._flag(`${FORCES[k]}, ${field === "release_i" ? "end i" : "end j"}`, values[k], (on) => this._do("release_flag", { field, k, on })));
    return [this._choice("Frame section", choices["frame.section"], section, (value) => this._do("set_section", { kind: "frame", value })), materials, this._angle("frame", angle),
      el("table", { className: "matrix" }, el("tr", {}, ["Releases", "End i", "End j"].map((t) => el("th", {}, t))),
        FORCES.map((name, k) => el("tr", {}, el("th", {}, name), flag("release_i", i, k), flag("release_j", j, k))))];
  }

  _shell({ section, material, angle }, { choices }) {
    return [this._choice("Shell section", choices["shell.section"], section, (value) => this._do("set_section", { kind: "shell", value })),
      this._choice("Material", choices.material, material, (value) => this._material("shell", value)), this._angle("shell", angle)];
  }

  _link({ prop, angle }, { choices }) {
    return [this._choice("Link property", choices["link.prop"], prop, (value) => this._do("set_prop", { kind: "link", value })), this._angle("link", angle)];
  }
}
