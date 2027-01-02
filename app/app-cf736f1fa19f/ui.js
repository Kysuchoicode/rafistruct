// Menus, Ribbon, toolbars, model tree and windows, arranged as interface.json says: the arrangement of the desktop program (tools/web_interface.py).
// A command is a name such as "a_open"; app.js says what it does and when it can be used.

// el("button", {onclick, className, ...}, child, "text", ...)
export function el(tag, properties = {}, ...children) {
  const { data, ...others } = properties, e = Object.assign(document.createElement(tag), others);
  Object.assign(e.dataset, data);
  e.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return e;
}

// --- popups: one menu, with menus inside it
const popups = document.getElementById("popups");
let opener = null;

export function closePopup() {
  popups.replaceChildren();
  opener?.setAttribute("aria-expanded", "false");
  opener = null;
}

function place(popup, x, y, otherX) {
  popups.append(popup);
  const { width, height } = popup.getBoundingClientRect();
  popup.style.left = `${Math.max(2, x + width > innerWidth - 2 ? (otherX ?? innerWidth) - width - 2 : x)}px`;
  popup.style.top = `${Math.max(2, Math.min(y, innerHeight - height - 2))}px`;
}

export function popupUnder(button, popup) {
  const same = opener === button;
  closePopup();
  if (same) return;
  opener = button;
  button.setAttribute("aria-expanded", "true");
  popup.classList.add("popup");
  const box = button.getBoundingClientRect();
  place(popup, box.left, box.bottom);
  popup.querySelector("button")?.focus({ preventScroll: true });
}

addEventListener("pointerdown", (e) => { if (opener && !popups.contains(e.target) && !opener.contains(e.target)) closePopup(); });
addEventListener("blur", closePopup);
addEventListener("resize", closePopup);
popups.addEventListener("keydown", (e) => {
  const menu = e.target.closest(".popup"), all = [...menu.querySelectorAll(":scope button")], k = all.indexOf(e.target);
  if (e.key === "ArrowDown") all[(k + 1) % all.length].focus();
  else if (e.key === "ArrowUp") all[(k + all.length - 1) % all.length].focus();
  else if (e.key === "ArrowRight" && e.target.classList.contains("more")) e.target.click();
  else if (["ArrowRight", "ArrowLeft"].includes(e.key) && opener?.parentElement.id === "menus") {
    const menus = [...opener.parentElement.children];
    menus[(menus.indexOf(opener) + (e.key === "ArrowRight" ? 1 : menus.length - 1)) % menus.length].click();
  } else return;
  e.preventDefault();
  e.stopPropagation();
});

// --- commands
export class Commands {
  // run(key): what a click does
  constructor(list, run) {
    this.list = list;
    this.run = run;
    this.state = {};
  }

  icon(key) {
    return svg(this.list[key]?.icon);
  }

  // What the mouse shows on a command
  tip(key) {
    const { text, keys, about } = this.list[key], { off } = this.state[key] ?? {};
    return [`${text.replace(/\.\.\.$/, "")}${keys ? ` (${keys})` : ""}`, about, off].filter(Boolean).join("\n");
  }

  // A button that shows the state of its command
  button(key, ...content) {
    const b = el("button", { type: "button", onclick: () => { closePopup(); this.run(key); } }, ...content);
    b.dataset.command = key;
    this.show(b);
    return b;
  }

  show(b) {
    const key = b.dataset.command, { off, on } = this.state[key] ?? {};
    b.title = this.tip(key);
    b.classList.toggle("off", Boolean(off));
    b.setAttribute("aria-disabled", String(Boolean(off)));
    if (this.list[key].checkable) b.setAttribute("aria-pressed", String(Boolean(on)));
  }

  // state: {key: {off: why it cannot be used, on: checked}}
  update(state) {
    this.state = state;
    for (const b of document.querySelectorAll("[data-command]")) this.show(b);
    for (const b of document.querySelectorAll("[data-menu]")) this.showMenu(b);
  }

  // A button with a menu is off when everything in it is
  showMenu(b) {
    b.classList.toggle("off", b.dataset.menu.split(" ").every((key) => this.state[key]?.off));
  }

  // A menu: commands, null for a line, [title, entries] for a menu inside it, {text, run, on} for an entry of the page itself, on: checked
  menu(entries) {
    const close = (level) => [...popups.children].slice(level).forEach((p) => p.remove());
    return el("div", { className: "menu" }, entries.map((entry) => {
      if (entry === null) return el("hr");
      if (!Array.isArray(entry) && typeof entry !== "string") {
        return el("button", { type: "button", ariaPressed: entry.on === undefined ? null : String(entry.on), onclick: () => { closePopup(); entry.run(); } }, svg(entry.icon), entry.text);
      }
      if (typeof entry === "string") {
        const { text, keys } = this.list[entry], b = this.button(entry, this.icon(entry), text, el("kbd", {}, keys));
        b.onmouseenter = () => close([...popups.children].indexOf(b.closest(".popup")) + 1);
        return b;
      }
      const open = () => {
        const level = [...popups.children].indexOf(b.closest(".popup")) + 1, box = b.getBoundingClientRect(), inner = this.menu(entry[1]);
        close(level);
        inner.classList.add("popup");
        place(inner, box.right - 2, box.top - 4, box.left + 4);
      };
      const keys = entry[1].every((e) => typeof e === "string") ? entry[1].join(" ") : "";
      const b = el("button", { type: "button", className: "more", data: keys ? { menu: keys } : {}, onclick: open, onmouseenter: open }, svg(""), entry[0].replace("&", ""));
      if (keys) this.showMenu(b);
      return b;
    }));
  }
}

export function svg(text) {
  const icon = el("span", { className: "icon" });
  icon.innerHTML = text ?? "";              // only from interface.json
  return icon;
}

// --- menu bar and Ribbon
export function menuBar(element, menus, commands) {
  for (const [title, entries] of menus) {
    const at = title.indexOf("&"), name = title.replace("&", "");
    const b = el("button", { type: "button", onclick: () => popupUnder(b, commands.menu(entries)) }, name.slice(0, at), el("u", {}, name[at]), name.slice(at + 1));
    b.setAttribute("aria-haspopup", "menu");
    b.onmouseenter = () => { if (opener && opener !== b && opener.parentElement === element) b.click(); };
    element.append(b);
  }
}

export class Ribbon {
  // file: [[title, entries]] of the File tab
  constructor(tabs, body, data, file, commands) {
    Object.assign(this, { tabs, body, commands });
    const fileButton = el("button", { type: "button", className: "file", onclick: () => popupUnder(fileButton, el("div", { className: "filemenu" },
      file.map(([title, entries]) => el("section", {}, el("h3", {}, title), commands.menu(entries))))) }, "File");
    tabs.append(fileButton);
    this.buttons = data.map((tab) => {
      const b = el("button", { type: "button", role: "tab", onclick: () => this.open(tab), ondblclick: () => this.fold(!this.folded) }, tab.title);
      b.setAttribute("aria-selected", "false");
      tabs.append(b);
      return [tab, b];
    });
    new ResizeObserver(() => this.fit()).observe(body);
    this.open(data[0]);
  }

  open(tab) {
    if (this.folded && this.tab === tab) this.fold(false);
    this.tab = tab;
    for (const [t, b] of this.buttons) b.setAttribute("aria-selected", String(t === tab));
    this.body.replaceChildren(...tab.groups.map((g) => this._group(g)));
    this.fit();
  }

  fold(folded) {
    this.folded = folded;
    this.body.hidden = folded;
  }

  _item({ label, large, commands: keys, icon }) {
    const { commands } = this, text = el("span", {}, label.replace("\n", " "));
    if (large) text.innerText = label;
    if (keys.length === 1) {
      const b = commands.button(keys[0], commands.icon(keys[0]), text);
      b.className += large ? " large" : " small";
      return b;
    }
    const b = el("button", { type: "button", className: `${large ? "large" : "small"} drop`, data: { menu: keys.join(" ") }, onclick: () => popupUnder(b, commands.menu(keys)) },
      svg(icon), text);
    commands.showMenu(b);
    return b;
  }

  _group(group) {
    const items = el("div", { className: "items" }), section = el("section", { className: "group" }, items, el("h3", {}, group.title));
    let column = null;
    for (const item of group.items) {
      if (item.large) column = null;
      else if (!column || column.childElementCount === 3) items.append(column = el("div", { className: "column" }));
      (item.large ? items : column).append(this._item(item));
    }
    return section;
  }

  // The groups that do not fit become one button each, from the right; the button opens the group
  fit() {
    const sections = [...this.body.children], { groups } = this.tab;
    sections.forEach((s, k) => { if (s.classList.contains("shrunk")) s.replaceWith(this._group(groups[k])); });
    if (matchMedia("(max-width: 760px)").matches || !this.body.clientWidth) return;
    for (let k = groups.length - 1; k >= 0 && this.body.scrollWidth > this.body.clientWidth; k--) {
      const group = groups[k], [first] = group.items;
      const b = el("button", { type: "button", className: "large drop", data: { menu: group.items.flatMap((i) => i.commands).join(" ") }, onclick: () => popupUnder(b, this._group(group)) },
        first.icon ? svg(first.icon) : this.commands.icon(first.commands[0]), el("span", {}, group.title));
      this.commands.showMenu(b);
      this.body.children[k].replaceWith(el("section", { className: "group shrunk" }, el("div", { className: "items" }, b), el("h3", {}, "\u00a0")));
    }
  }
}

// --- model tree. entries: [{text, action, name, children}]; opened(entry): a double click. Lines stay open when the tree is shown again
const OPEN = ["Project", "Properties", "Structural Objects", "Loads"];
const title = (entry) => entry.text.replace(/ \(\d+\)$/, "");

export function showTree(element, entries, opened) {
  const open = new Set(element.childElementCount ? [...element.querySelectorAll("details[open]")].map((d) => d.dataset.path) : OPEN);
  const line = (entry, path) => {
    const here = path ? `${path}/${title(entry)}` : title(entry);
    const text = el("span", { tabIndex: -1, ondblclick: () => opened(entry), onclick: () => { element.querySelector(".chosen")?.classList.remove("chosen"); text.classList.add("chosen"); } }, entry.text);
    if (!entry.children.length) return el("div", {}, text);
    text.onclick = (e) => { e.preventDefault(); element.querySelector(".chosen")?.classList.remove("chosen"); text.classList.add("chosen"); };
    return el("details", { open: open.has(here), data: { path: here } }, el("summary", {}, text), entry.children.map((c) => line(c, here)));
  };
  element.replaceChildren(...entries.map((e) => line(e, "")));
}

// --- windows. buttons: [[text, run or null, main]]; run returns false to keep the window open. ended(): after the window was closed in any way
const windows = document.getElementById("windows");
const open = new Map();

export function closeWindow(name) {
  open.get(name)?.remove();
  open.delete(name);
}

export function showWindow(name, content, buttons, { modal = false, resize = false, entered = null, ended = null, leave = null } = {}) {
  closeWindow(name);
  // leave(): a question before the window closes
  const close = async () => { if (leave && !(await leave())) return; closeWindow(name); closed?.focus?.(); ended?.(); }, closed = document.activeElement;
  const act = (run) => () => { if (run?.() !== false) close(); };
  const head = el("h2", {}, name, el("button", { type: "button", className: "close", ariaLabel: "Close", onclick: close }, "×"));
  const form = el("form", { onsubmit: (e) => { e.preventDefault(); act(entered ?? buttons.find((b) => b[2])?.[1])(); } }, el("div", { className: "content" }, content),
    el("menu", {}, buttons.map(([text, run, main]) => el("button", { type: main ? "submit" : "button", className: main ? "main" : "", onclick: main ? null : act(run) }, text))));
  const w = el("dialog", { className: resize ? "resize" : "" }, head, form);
  w.setAttribute("aria-label", name);
  w.oncancel = (e) => { e.preventDefault(); close(); };
  windows.append(w);
  open.set(name, w);
  if (modal) w.showModal();
  else w.show();
  // in the middle; then it can be moved by its title
  form.querySelector("input:enabled, select:enabled, .main")?.focus();
  const box = w.getBoundingClientRect();
  let [x, y] = [Math.max(0, (innerWidth - box.width) / 2), Math.max(0, (innerHeight - box.height) / 2.6)];
  const move = () => Object.assign(w.style, { left: `${x}px`, top: `${y}px` });
  move();
  // a window that grows, for a choice that asks for more, stays on the screen with its buttons
  new ResizeObserver(() => {
    const { width, height } = w.getBoundingClientRect();
    const inside = [Math.max(0, Math.min(x, innerWidth - width)), Math.max(0, Math.min(y, innerHeight - height))];
    if (height && (inside[0] < x || inside[1] < y)) [x, y] = inside, move();
  }).observe(w);
  head.onpointerdown = (e) => {
    if (e.target !== head) return;
    head.setPointerCapture(e.pointerId);
    let last = [e.clientX, e.clientY];
    head.onpointermove = (m) => {
      x = Math.max(60 - box.width, Math.min(innerWidth - 60, x + m.clientX - last[0]));
      y = Math.max(0, Math.min(innerHeight - 30, y + m.clientY - last[1]));
      last = [m.clientX, m.clientY];
      move();
    };
    head.onpointerup = () => { head.onpointermove = null; };
  };
  return w;
}

export const windowOf = (name) => open.get(name);

// A question with its answers [[text, value, main]]; null when the window is closed without one
export function question(title, text, answers) {
  return new Promise((resolve) => {
    let answer = null;
    showWindow(title, el("p", {}, text), answers.map(([label, value, main]) => [label, () => { answer = value; }, main]), { modal: true, ended: () => resolve(answer) });
  });
}

// --- forms
export function group(name, ...children) {
  return el("fieldset", {}, el("legend", {}, name), ...children);
}

export function choice(name, options, value) {
  return el("select", { name }, options.map(([v, text]) => el("option", { value: v, selected: v === value }, text)));
}

export function row(text, control) {
  return el("label", { className: "line" }, text, control);
}

// off: why this cannot be used here
export function check(name, text, checked, off = "") {
  return el("label", { className: `check${off ? " off" : ""}`, title: off }, el("input", { type: "checkbox", name, checked, disabled: Boolean(off) }), text);
}

export function radio(name, options, value, off = "") {
  return options.map(([v, text, no = off]) => el("label", { className: `check${no ? " off" : ""}`, title: no },
    el("input", { type: "radio", name, value: v, checked: v === value && !no, disabled: Boolean(no) }), text));
}

export const number = (name, value, properties = {}) => el("input", { type: "number", name, value, step: "any", ...properties });

// {name: text, number, or true and false}
export function read(form) {
  const out = {};
  for (const e of form.elements) {
    if (!e.name || (e.type === "radio" && !e.checked)) continue;
    out[e.name] = e.type === "checkbox" ? e.checked : e.type === "number" ? Number(e.value) : e.value;
  }
  return out;
}
