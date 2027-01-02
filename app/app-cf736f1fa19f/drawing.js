// Drawing with the mouse in one view (ROADMAP 19.1): which point a click takes, what a click would make, and the grid lines and cells of
// the quick commands. As in the desktop program (gui/viewer.py, gui/snapping.py). It changes nothing itself: it tells the page what was drawn.
export const SNAP_MODES = ["node", "frame", "shell", "rect_shell", "poly_shell", "link1", "link2", "measure"];     // a click takes a point
export const CELL_MODES = { quick_shell: [["XY", "XZ", "YZ"], "Quick shell drawing works in plan or elevation"],
  quick_beam: [["XY"], "Secondary beams are drawn in a plan view"], quick_brace: [["XZ", "YZ"], "Braces are drawn in an elevation view"] };
export const BOX_MODES = ["quick_frame", ...Object.keys(CELL_MODES)];                       // a click or a box takes grid lines or cells
export const DRAW_MODES = [...SNAP_MODES, ...BOX_MODES, "reshape"];
export const SNAPS = { points: "Grid intersection", middles: "Middle of a frame", crossings: "Crossing of frames", perpendicular: "Perpendicular", lines: "On a frame", fine: "Fine grid" };

const LINE = 10;                // pixels: a click takes a grid line that is not farther away
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const along = (a, d, t) => [a[0] + t * d[0], a[1] + t * d[1], a[2] + t * d[2]];

// Corners of the rectangle with sides along the axes and opposite corners a, b, as geometry.rectangle; null if there is none
function rectangle(a, b, axis) {
  const same = a.map((v, k) => Math.abs(v - b[k]) <= 1e-9 * Math.max(1, ...a.map(Math.abs), ...b.map(Math.abs)));
  if (same.filter(Boolean).length !== 1 || (axis !== null && !same[axis])) return null;
  const [u] = [0, 1, 2].filter((k) => !same[k]), p = [...a], q = [...b];
  p[u] = b[u];
  q[u] = a[u];
  return [a, p, b, q];
}

export class Pen {
  // events: {draw(what, data), say(text), crossings(names) -> promise of points}; snaps: the chosen ones of Draw > Snap to
  constructor(view, snaps, events) {
    Object.assign(this, { view, snaps, events, points: [], at: null, drag: null });
    this.changed();
  }

  // The model, the plane or the kinds of points are not those of before
  changed() {
    this.targets = this.segments = this.cells = null;
    this.at = null;
    if (this.drag && !this.view.model?.nodes[this.drag]) this.drag = null;
  }

  get busy() {
    return Boolean(this.points.length || this.drag);
  }

  cancel() {
    Object.assign(this, { points: [], drag: null, at: null });
    this.view.measured = null;
    this.targets = null;
    this.view.render();
  }

  _frames() {
    return this.view.seen.frame.filter(([n]) => !this.drag || !this.view.model.frames[n].nodes.includes(this.drag));
  }

  // Nodes first, so that a node wins over a grid intersection or a middle at the same place
  _targets() {
    if (this.targets) return this.targets;
    const { view, snaps } = this, { grid } = view, out = this.targets = [];
    if (snaps.has("points")) {
      for (const [n, p] of view.seen.node) if (n !== this.drag) out.push([p, `Node ${n}`]);
      if (view.options.grid) for (const [x] of grid.x) for (const [y] of grid.y) for (const [z] of grid.z) if (view._inPlane([[x, y, z]])) out.push([[x, y, z], SNAPS.points]);
    }
    const frames = this._frames();
    if (snaps.has("middles")) for (const [, [a, b]] of frames) out.push([along(a, sub(b, a), 0.5), SNAPS.middles]);
    if (snaps.has("crossings") && frames.length > 1) {
      this.events.crossings(frames.map(([n]) => n)).then((points) => { if (this.targets === out) for (const p of points) out.push([p, SNAPS.crossings]); }, () => {});
    }
    return out;
  }

  // [point, its name] that the mouse takes at a place of the window, or null
  snap(x, y, radius = this.view.look.snap) {
    const { view, snaps } = this, groups = [this._targets()];
    if (snaps.has("perpendicular") && this.points.length) {
      const from = this.points.at(-1), feet = [], small = 1e-5 * view.model.size;
      for (const [, [a, b]] of this._frames()) {
        const d = sub(b, a), t = dot(sub(from, a), d) / dot(d, d), p = along(a, d, t);
        if (t >= 0 && t <= 1 && Math.hypot(...sub(p, from)) > small) feet.push([p, SNAPS.perpendicular]);
      }
      groups.push(feet);
    }
    for (const group of groups) {
      let best = null, least = Infinity;
      for (const item of group) {
        const [u, v] = view.screen(item[0]), d = Math.round(1e3 * Math.hypot(u - x, v - y)) / 1e3;
        if (d < least) [best, least] = [item, d];
      }
      if (least <= radius) return best;
    }
    if (snaps.has("lines")) {
      let best = null, least = radius / 2;
      for (const [, P] of this._frames()) {
        const d = view.distance([x, y], ...P);
        if (d <= least) [best, least] = [P, d];
      }
      if (best) {
        // the point of the frame that is nearest to the line of sight
        const [p, u] = view.sight(x, y), d = sub(best[1], best[0]), across = along(d, u, -dot(d, u)), size = dot(across, across);
        const t = size < 1e-24 * dot(d, d) ? 0.5 : dot(sub(p, best[0]), across) / size;
        return [along(best[0], d, Math.min(1, Math.max(0, t))), SNAPS.lines];
      }
    }
    if (snaps.has("fine") && view.axis !== null) {
      const [p, u] = view.sight(x, y), value = view.levels[view.level][0], on = along(p, u, (value - p[view.axis]) / u[view.axis]), { fine } = view.model;
      const q = on.map((v, k) => (k === view.axis ? value : Math.round(v / fine) * fine + 0)), [a, b] = view.screen(q);
      if (Math.hypot(a - x, b - y) <= radius) return [q, SNAPS.fine];
    }
    return null;
  }

  // Parts of the grid lines between two others, in this view
  _segments() {
    if (this.segments) return this.segments;
    const axes = ["x", "y", "z"].map((a) => this.view.grid[a].map(([v]) => v)), out = this.segments = [];
    for (const k of [0, 1, 2]) {
      const [u, w] = [0, 1, 2].filter((i) => i !== k);
      for (const a of axes[u]) for (const b of axes[w]) for (let i = 0; i + 1 < axes[k].length; i++) {
        const P = [axes[k][i], axes[k][i + 1]].map((v) => { const p = [0, 0, 0]; p[k] = v; p[u] = a; p[w] = b; return p; });
        if (this.view._inPlane(P)) out.push(P);
      }
    }
    return out;
  }

  // Cells of the grid in a plan or elevation: four corners around each
  _cells() {
    if (this.cells) return this.cells;
    const { view } = this, k = view.axis, out = this.cells = [];
    if (k === null) return out;
    const [u, w] = [0, 1, 2].filter((i) => i !== k), [A, B] = [u, w].map((i) => view.grid["xyz"[i]].map(([v]) => v)), value = view.levels[view.level][0];
    for (let i = 0; i + 1 < A.length; i++) for (let j = 0; j + 1 < B.length; j++) {
      out.push([[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => { const p = [0, 0, 0]; p[k] = value; p[u] = A[a]; p[w] = B[b]; return p; }));
    }
    return out;
  }

  // The grid line or cell at a place of the window, or null
  _quick(x, y) {
    const { view } = this;
    if (view.mode !== "quick_frame") return this._cells().find((c) => view.inside([x, y], c)) ?? null;
    let best = null, least = LINE;
    for (const P of this._segments()) {
      const d = view.distance([x, y], ...P);
      if (d < least) [best, least] = [P, d];
    }
    return best;
  }

  _fits() {
    const [views, text] = CELL_MODES[this.view.mode] ?? [[this.view.view]];
    if (!views.includes(this.view.view)) this.events.say(text);
    return views.includes(this.view.view);
  }

  // --- the mouse
  move(x, y) {
    const { mode } = this.view, now = SNAP_MODES.includes(mode) || this.drag ? this.snap(x, y) : BOX_MODES.includes(mode) ? this._quick(x, y) : null;
    if (JSON.stringify(now) === JSON.stringify(this.at)) return;            // a large model is not drawn for nothing
    this.at = now;
    this.view.render();
  }

  leave() {
    if (!this.at || this.drag) return;
    this.at = null;
    this.view.render();
  }

  click(x, y, radius) {
    const { view, events } = this, { mode } = view;
    if (mode === "reshape") return events.say("Press the left button on a node and drag it");
    if (BOX_MODES.includes(mode)) {
      if (!this._fits()) return undefined;
      const found = this._quick(x, y);
      if (found) return events.draw(mode, [found]);
      return events.say(mode === "quick_frame" ? "Click near a grid line to draw a frame between two intersections" : "Click inside a grid cell");
    }
    const taken = this.snap(x, y, radius);
    if (!taken) return events.say("Click a node, a grid intersection or a point of Draw > Snap to");
    const [p] = taken, { points } = this;
    this.at = null;
    if (mode === "node" || mode === "link1") return events.draw(mode, mode === "node" ? p : [p]);
    if (mode === "poly_shell" && points.length > 2 && Math.hypot(...sub(points[0], p)) <= 1e-5 * this.view.model.size) return this.finish();
    points.push(p);
    if (mode === "measure") events.measure(view, points);
    if (mode === "frame" && points.length > 1) {
      const [a, b] = points;
      this.points = [b];
      events.draw("frame", [a, b]);
    } else if (mode === "link2" && points.length > 1) {
      this.points = [];
      events.draw("link2", points);
    } else if (mode === "shell" && points.length === 4) {
      this.points = [];
      events.draw("shell", points);
    } else if (mode === "rect_shell" && points.length === 2) {
      this.points = [];
      events.draw("rectangle", points);
    }
    return this.view.render();
  }

  // Close the polygon that is drawn. false: there is none with three corners
  finish() {
    if (this.view.mode !== "poly_shell" || this.points.length < 3) return false;
    const { points } = this;
    this.cancel();
    this.events.draw("polygon", points);
    return true;
  }

  // Every grid line or cell in a box
  box(x1, y1, x2, y2) {
    if (!this._fits()) return undefined;
    const { mode } = this.view, [xa, xb] = [Math.min(x1, x2), Math.max(x1, x2)], [ya, yb] = [Math.min(y1, y2), Math.max(y1, y2)];
    const found = (mode === "quick_frame" ? this._segments() : this._cells()).filter((P) => P.every((p) => { const [x, y] = this.view.screen(p); return x >= xa && x <= xb && y >= ya && y <= yb; }));
    if (found.length) return this.events.draw(mode, found);
    return this.events.say(mode === "quick_frame" ? "No grid segment lies in the box" : "No grid cell lies in the box (plan or elevation)");
  }

  // Reshape: a node follows the mouse with the ends of the elements at it
  grab(name) {
    this.drag = name;
    this.targets = null;
  }

  drop(x, y) {
    const name = this.drag, taken = this.snap(x, y);
    this.cancel();
    if (taken) this.events.draw("reshape", [name, taken[0]]);
    else this.events.say("Not moved: drop the node on a node, a grid intersection or a point of Draw > Snap to");
  }

  _neighbours(name) {
    const { nodes, frames, shells, links } = this.view.model, out = [];
    for (const [a, b] of [...Object.values(frames).map((f) => f.nodes), ...Object.values(links).filter((l) => l.length > 1)]) if (a === name || b === name) out.push(nodes[a === name ? b : a]);
    for (const { nodes: q } of Object.values(shells)) {
      const k = q.indexOf(name);
      if (k >= 0) out.push(nodes[q[(k + 3) % 4]], nodes[q[(k + 1) % 4]]);
    }
    return out;
  }

  // What a click would make, over the picture of the view
  paint(ink) {
    const { view, points, at } = this, { mode } = view, screen = (p) => view.screen(p), quick = BOX_MODES.includes(mode);
    const line = (P, closed = false) => {
      ink.beginPath();
      P.forEach((p, k) => { const [x, y] = screen(p); if (k) ink.lineTo(x, y); else ink.moveTo(x, y); });
      if (closed) ink.closePath();
      ink.stroke();
    };
    ink.save();
    ink.strokeStyle = ink.fillStyle = view.ink.rubber;
    ink.lineWidth = 2;
    if (quick && at) {
      line(at, mode !== "quick_frame");
      ink.globalAlpha = 0.15;
      if (mode !== "quick_frame") ink.fill();
      ink.restore();
      return;
    }
    if (at && this.drag) for (const p of this._neighbours(this.drag)) line([p, at[0]]);
    else if (points.length) {
      const corners = mode === "rect_shell" && at ? rectangle(points[0], at[0], view.axis) : null;
      if (corners) line(corners, true);
      else line(at ? [...points, at[0]] : points);
    }
    for (const p of points) {
      const [x, y] = screen(p);
      ink.beginPath();
      ink.arc(x, y, 5, 0, 2 * Math.PI);
      ink.fill();
    }
    if (at) {
      const [x, y] = screen(at[0]);
      ink.strokeStyle = "#E60000";
      ink.beginPath();
      ink.arc(x, y, 5, 0, 2 * Math.PI);
      ink.stroke();
      ink.textAlign = "left";
      ink.font = '13px "Segoe UI", system-ui, sans-serif';
      ink.fillStyle = "rgba(255,255,255,0.8)";
      ink.fillRect(x + 7, y - 24, ink.measureText(at[1]).width + 6, 17);
      ink.fillStyle = "#000000";
      ink.fillText(at[1], x + 10, y - 15);
    }
    ink.restore();
  }
}
