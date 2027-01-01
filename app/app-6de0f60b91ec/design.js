// The windows with the results of the member checks (ROADMAP 19.3): summary table, checks of one member, interaction diagram of a concrete column.
// All numbers and texts come from engine.py.
import { choice, el, number, row, showWindow, windowOf } from "./ui.js";

export const SUMMARY = "Design Summary";
const STATUS = { pass: "pass", fail: "fail", "not supported": "not", "needs reinforcement": "needs" };

// ask: see app.js. chosen(frame): a line was clicked
export async function summaryWindow(ask, chosen) {
  let data = await ask("design_summary", 0), by = null, down = false;
  const body = el("tbody"), shown = el("p", { className: "hint" }), least = number("least", 0, { min: 0, step: 0.1 });
  const fill = () => {
    const rows = by === null ? data.rows : data.rows.toSorted((a, b) => {
      const [x, y] = [a[by], b[by]], order = typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y), "en", { numeric: true });
      return down ? -order : order;
    });
    body.replaceChildren(...rows.map((r) => el("tr", { onclick: () => chosen(r[0]) }, r.map((v, k) => el("td", { className: k === 2 ? STATUS[v] : typeof v === "number" ? "number" : "" },
      typeof v === "number" ? v.toFixed(3) : v)))));
    shown.textContent = `${data.rows.length} of ${data.checked} checked members shown. Click a line to select the frame, right click the frame in a view for all its checks.`;
  };
  least.onchange = async () => { data = await ask("design_summary", Number(least.value) || 0); fill(); };
  const head = el("tr", {}, data.header.map((h, k) => el("th", { title: "Sort", onclick: () => { [by, down] = [k, by === k && !down]; fill(); } }, h)));
  fill();
  showWindow(SUMMARY, [el("p", {}, data.text), el("details", {}, el("summary", {}, "Combinations"), el("p", {}, data.combinations)), data.warning ? el("p", { className: "bad" }, data.warning) : "",
    el("div", { className: "row" }, row("Show ratios from", least), el("span", { className: "hint" }, "(members that are not supported or need reinforcement are always shown)")),
    el("div", { className: "scroll" }, el("table", { id: "summary" }, el("thead", {}, head), body)), shown], [["Close", null, true]], { resize: true });
}

const PAGE = `<style>body { font: 13px "Segoe UI", system-ui, sans-serif; color: #102030; margin: 8px 12px; } th { text-align: left; padding-right: 10px; font-weight: 600; }
  td, th { padding: 1px 8px 1px 0; vertical-align: top; } .pass { color: #14653a; } .fail { color: #b3261e; } .ns { color: #8a5300; } .steel { color: #6b3fa0; }</style>`;
const members = new Set();

export async function memberWindow(ask, frame) {
  const { html, plots } = await ask("design_member", frame), title = `Frame ${frame}: Design`;
  members.add(title);
  // a page of its own without scripts: names in the model are texts of others
  const text = html ? el("iframe", { className: "report", title, sandbox: "", srcdoc: PAGE + html }) : el("p", {}, "This frame was not part of the last design check.");
  if (!plots.length) return showWindow(title, text, [["Close", null, true]]);
  const canvas = el("canvas", { className: "plot", hidden: true }), hint = el("p", { className: "hint", hidden: true }, "Curve: design resistance. Small points: design forces of all "
    + "combinations and stations. Large point: the governing ones. The check follows the whole surface N, M2, M3, so a point inside the curves of N - M3 and N - M2 can still fail with both moments.");
  const pick = choice("plot", [["", "Checks"], ...plots.map((p, k) => [String(k), `Interaction diagram ${p.name}`])], "");
  pick.onchange = () => {
    text.hidden = pick.value !== "";
    canvas.hidden = hint.hidden = pick.value === "";
    if (pick.value) draw(canvas, plots[pick.value]);
  };
  return showWindow(title, [row("Show", pick), text, canvas, hint], [["Close", null, true]]);
}

// The windows with results that are no longer valid
export function outdated(closeWindow) {
  [SUMMARY, ...members].filter(windowOf).forEach(closeWindow);
  members.clear();
}

// As InteractionWidget of the desktop program
function draw(canvas, { x, y, curve, forces, governing }) {
  const W = canvas.clientWidth || 720, H = Math.round(Math.min(0.62 * W, 0.5 * innerHeight)), ratio = Math.min(devicePixelRatio, 2), ink = canvas.getContext("2d");
  Object.assign(canvas, { width: W * ratio, height: H * ratio });
  canvas.style.height = `${H}px`;
  ink.scale(ratio, ratio);
  ink.font = '11px "Segoe UI", system-ui, sans-serif';
  const [left, right, top, bottom] = [70, 30, 30, 34], all = [...curve, ...forces, governing, [0, 0]];
  const ends = [0, 1].map((k) => {
    const v = all.map((p) => p[k]), [a, b] = [Math.min(...v), Math.max(...v)], more = 0.04 * Math.max(b - a, 1e-9);
    return [a - more, b + more];
  });
  const at = ([p, q]) => [left + ((W - left - right) * (p - ends[0][0])) / (ends[0][1] - ends[0][0]), H - bottom - ((H - top - bottom) * (q - ends[1][0])) / (ends[1][1] - ends[1][0])];
  const line = (points, color, width) => { ink.strokeStyle = color; ink.lineWidth = width; ink.beginPath(); points.forEach((p) => ink.lineTo(...at(p))); ink.stroke(); };
  for (const k of [0, 1]) {
    const [a, b] = ends[k], ten = 10 ** Math.floor(Math.log10((b - a) / 4)), step = ten * [1, 2, 5, 10].find((f) => (b - a) / (f * ten) <= 8);
    for (let n = Math.ceil(a / step); n <= Math.floor(b / step); n++) {
      const v = n * step, color = n === 0 ? "#8895A2" : "#E3E8ED";
      line(k ? [[ends[0][0], v], [ends[0][1], v]] : [[v, ends[1][0]], [v, ends[1][1]]], color, 1);
      ink.fillStyle = "#405060";
      ink.textAlign = k ? "right" : "center";
      const [px, py] = at(k ? [ends[0][0], v] : [v, ends[1][0]]);
      ink.fillText(String(Number(v.toPrecision(6))), k ? px - 6 : px, k ? py + 4 : py + 13);
    }
  }
  if (curve.length) {
    line([...curve, curve[0]], "#203040", 1.8);
    ink.fillStyle = "rgb(58 123 200 / 0.18)";
    ink.fill();
  }
  const dot = (p, size, color) => { ink.fillStyle = color; ink.beginPath(); ink.arc(...at(p), size, 0, 2 * Math.PI); ink.fill(); };
  forces.forEach((p) => dot(p, 2.5, "#E07B24"));
  dot(governing, 5, "#C81E1E");
  ink.fillStyle = "#203040";
  ink.textAlign = "left";
  ink.fillText(y, 6, 16);
  ink.textAlign = "right";
  ink.fillText(x, W - right, H - 4);
}
