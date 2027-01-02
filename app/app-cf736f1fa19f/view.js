// One view window: the 3D view, or a plan or elevation at a grid line. It draws the numbers of engine.py and calculates no results.
// Z is up, lengths are those of the model. Colours, sizes, camera and mouse are those of the desktop program (gui/viewer.py).
import * as THREE from "three";
import { LineMaterial } from "./three/lines/LineMaterial.js";
import { LineSegments2 } from "./three/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "./three/lines/LineSegmentsGeometry.js";
import { BOX_MODES, DRAW_MODES, Pen } from "./drawing.js";

// The color map RdYlBu of ColorBrewer, from blue (smallest) to red (largest): shell forces
const RDYLBU = ["#313695", "#4575b4", "#74add1", "#abd9e9", "#e0f3f8", "#ffffbf", "#fee090", "#fdae61", "#f46d43", "#d73027", "#a50026"]
  .map((c) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16)));
const SMOOTH = 256, CYCLE = 1600;          // colours of a continuous contour; milliseconds of a cycle of the animation

// n colours [red, green, blue] of a map, from the smallest to the largest value
function colors(map, n) {
  return Array.from({ length: n }, (_, k) => {
    const at = (k / (n - 1)) * (map.length - 1), i = Math.min(Math.floor(at), map.length - 2);
    return [0, 1, 2].map((j) => Math.round(map[i][j] + (at - i) * (map[i + 1][j] - map[i][j])));
  });
}

const AXIS = { "3D": null, XY: 2, XZ: 1, YZ: 0 };
const DIRECTION = { "3D": [1, -1.4, 0.9], XY: [0, 0, 1], XZ: [0, -1, 0], YZ: [1, 0, 0] };      // from the model to the eye
const ANGLE = 30, TURN = 0.4;               // degrees: of the 3D camera; for a pixel of the mouse
const QUAD = [0, 1, 2, 0, 2, 3];

const add = (a, b, f = 1) => [a[0] + f * b[0], a[1] + f * b[1], a[2] + f * b[2]];
const key = (kind, name) => `${kind} ${name}`;

export function short(v) {
  const a = Math.abs(v);
  return a === 0 ? "0" : a >= 1000 || a < 0.01 ? String(Number(v.toPrecision(3))) : v.toFixed(2);
}

export class View {
  // style: {turbo} of interface.json and looks: the colours and sizes that engine.py gives (forms_options.look), for the screen and for paper. events: {activated(view), clicked(object), boxed(objects), info(object), hover(object, point, place),
  // drawn(view), modeEnded()} and those of Pen in drawing.js. snaps: kinds of points that drawing takes
  constructor(element, style, events, snaps) {
    Object.assign(this, { element, style, events });
    // as DisplayOptions of the desktop program (gui/display.py)
    this.options = { joint_labels: false, joint_restraints: true, joint_springs: true, joint_diaphragms: true, joint_invisible: false, frame_labels: false, frame_sections: false,
      frame_local_axes: false, frame_releases: true, frame_end_offsets: true, frame_modifiers: false, frame_limits: false, frame_springs: false, frames_visible: true, shell_labels: false,
      shell_sections: false, shell_local_axes: false, shell_modifiers: false, shell_springs: false, shells_visible: true, link_labels: false, link_sections: false, links_visible: true,
      grid: true, color_by: "sections", view_type: "standard", shrink: false, fill: true, edges: true };
    this.paper = false;                         // drawn with the colours of the printer
    this.limits = null;                         // [[lowest, highest] of X, Y, Z], null: no limit
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setClearAlpha(0);
    this.overlay = document.createElement("canvas");            // labels, axes, the box of the mouse
    this.overlay.className = "overlay";
    element.append(this.renderer.domElement, this.overlay);
    this.scene = new THREE.Scene();
    this.scene.add(new THREE.AmbientLight("#ffffff", 1.6));
    this.sun = new THREE.DirectionalLight("#ffffff", 1.6);
    this.scene.add(this.sun, this.sun.target);
    this.cameras = { true: new THREE.PerspectiveCamera(ANGLE, 1, 0.1, 10), false: new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10) };
    this.view = "3D";
    this.level = 0;
    this.mode = "select";
    this.hidden = new Set();
    this.selection = new Set();
    this.zooms = [];
    this.labels = [];
    this.model = this.result = null;
    this.drawn = new THREE.Group();
    this.chosen = new THREE.Group();
    this.scene.add(this.drawn, this.chosen);
    this.dot = dotTexture();
    this.pen = new Pen(this, snaps, events);
    this.look_from("3D");
    this._mouse();
    new ResizeObserver(() => this._resize()).observe(element);
    this._resize();
  }

  // Colours, sizes and distances of the preferences
  get look() {
    return this.style.looks?.[`${this.paper ? "paper" : "screen"}${this.options.color_by === "white" ? "White" : ""}`];
  }

  get ink() {
    return this.look.colors;
  }

  get symbol() {
    return 0.022 * this.model.size * this.look.symbol;
  }

  // --- what is shown
  setModel(model, keep = false) {
    this.stop();
    this.model = model;
    this.result = null;
    if (!keep) {
      this.hidden = new Set();
      this.limits = null;
      // the graphics card has 7 digits only: draw around the middle of the model
      this.middle = model.low.map((v, k) => (v + model.high[k]) / 2);
      this.level = Math.min(this.view === "XY" ? 1 : this.level, this.levels.length - 1);
      this.pen.cancel();
      this.fit();
    }
    this.level = Math.min(this.level, this.levels.length - 1);           // grid lines were deleted
    this.redraw();
  }

  // kind: "deformed", "diagram", "contour", "design", "loads", "reactions" or null (the model alone); data: the answer of engine.py; how: {userScale, limits, ...} of the result window, null where it says Automatic
  setResult(kind, data, how = {}) {
    this.stop();
    this.result = kind && { kind, data, ...how };
    this.redraw();
  }

  setOptions(options) {
    Object.assign(this.options, options);
    this.redraw();
  }

  setHidden(objects) {
    this.hidden = new Set(objects.map(([kind, name]) => key(kind, name)));
    this.redraw();
  }

  setSelection(objects) {
    this.selection = new Set(objects.map(([kind, name]) => key(kind, name)));
    this._drawSelection();
    this.render();
  }

  // --- the plane of a plan or elevation
  get axis() {
    return AXIS[this.view];
  }

  // [coordinate, label] of the grid lines that the view can stand on
  get levels() {
    const lines = this.axis === null ? [] : this.model?.grid["xyz"[this.axis]];
    return lines?.length ? lines : [[0, ""]];
  }

  setView(view) {
    this.view = view;
    if (view !== "3D") {
      this.level = Math.min(this.level, this.levels.length - 1);
      if (view === "XY" && this.level === 0 && this.levels.length > 1) this.level = 1;
    }
    this.zooms = [];
    this.pen.cancel();
    this.look_from(view);
    this.redraw();
  }

  moveLevel(step) {
    if (this.axis === null) return;
    this.level = Math.max(0, Math.min(this.levels.length - 1, this.level + step));
    this.redraw();
  }

  // Do points lie in the plane of this window? far: objects may lie as far from it as the preferences allow
  _inPlane(points, far = 0) {
    if (this.axis === null) return true;
    const value = this.levels[this.level][0], most = Math.max(far * (1 + 1e-9), 1e-5 * this.model.size);
    return points.every((p) => Math.abs(p[this.axis] - value) <= most);
  }

  _inLimits(points) {
    const small = 1e-5 * this.model.size;
    return !this.limits || points.every((p) => this.limits.every(([a, b], k) => p[k] >= (a ?? -Infinity) - small && p[k] <= (b ?? Infinity) + small));
  }

  _shown(points) {
    return this._inPlane(points, this.model.cut) && this._inLimits(points);
  }

  // The grid lines within the limits
  get grid() {
    const { grid, size } = this.model, { limits } = this;
    if (!limits) return grid;
    return Object.fromEntries(["x", "y", "z"].map((a, k) => [a, grid[a].filter(([v]) => v >= (limits[k][0] ?? -Infinity) - 1e-6 * size && v <= (limits[k][1] ?? Infinity) + 1e-6 * size)]));
  }

  // Lowest and highest corner of the model and its grid, cut at the limits
  get bounds() {
    const { low, high } = this.model, a = low.map((v, k) => Math.max(v, this.limits?.[k][0] ?? -Infinity)), b = high.map((v, k) => Math.min(v, this.limits?.[k][1] ?? Infinity));
    return a.every((v, k) => v <= b[k]) ? [a, b] : [low, high];
  }

  setLimits(limits) {
    this.limits = limits;
    this.zooms = [];
    this.redraw();
    this.fit();
  }

  // The units of the model have changed: every length is multiplied by factor
  converted(factor) {
    this.middle = this.model.low.map((v, k) => (v + this.model.high[k]) / 2);
    this.limits = this.limits?.map((pair) => pair.map((v) => (v === null ? null : v * factor))) ?? null;
    this.zooms = [];
    this.redraw();
    this.fit();
  }

  // The objects in the plane that are not hidden: {nodes: [[name, point]], frames: [[name, [point, point]]], ...}
  _collect() {
    const { nodes, frames, shells, links } = this.model, { options } = this;
    const at = (names) => names.map((n) => nodes[n]);
    const take = (kind, table, points, on = true) => (on ? Object.keys(table).map((n) => [n, points(table[n])])
      .filter(([n, P]) => !this.hidden.has(key(kind, n)) && this._shown(P)) : []);
    this.seen = {
      node: take("node", nodes, (p) => [p]).map(([n, [p]]) => [n, p]), frame: take("frame", frames, (f) => at(f.nodes), options.frames_visible),
      shell: take("shell", shells, (s) => at(s.nodes), options.shells_visible),
      // a link to the ground is drawn below its node
      link: take("link", links, at, options.links_visible).map(([n, P]) => [n, P.length > 1 ? P : [add(P[0], [0, 0, -0.05 * this.model.size]), P[0]]]),
    };
  }

  // The names of the objects that are seen, for the loads and reactions
  names() {
    const of = (kind) => this.seen[kind].map(([n]) => n);
    return JSON.stringify({ node: of("node"), frame: of("frame"), shell: of("shell") });
  }

  redraw() {
    clear(this.drawn);
    this.labels = [];
    this.diagrams = [];
    this.moving = [];
    if (this.model) {
      this._collect();
      const kind = this.result?.kind;
      if (this.options.grid) this._drawGrid();
      this._drawModel(kind === "deformed" || kind === "diagram");
      if (kind === "deformed") this._drawDeformed();
      if (kind === "diagram") this._drawDiagram();
      if (kind === "contour") this._drawContour();
      if (kind === "design") this._drawRatios();
      if (kind === "loads" || kind === "reactions") this._drawLoads(kind);
      if (kind !== "deformed" && kind !== "diagram") this._drawAssigned();
      if (this.axis === null) this._drawPlanes(this.events.planes() ?? []);
      this._drawSelection();
      this.pen.changed();
    }
    this.render();
    this.events.drawn(this);
  }

  // --- animation of the deformed shape
  play() {
    const start = performance.now();
    const step = (now) => {
      this._phase(this._factor(((now - start) / CYCLE) % 1));
      this.render();
      this.timer = requestAnimationFrame(step);
    };
    this.stop();
    this.timer = requestAnimationFrame(step);
  }

  // Factor on the displacements at a time from 0 to 1 of the cycle. increments: pictures in a quarter of it, as in the desktop program; 0: as many as the screen shows
  _factor(time) {
    const { increments, positive } = this.result ?? {}, n = Number(increments ?? 0), s = Math.sin((n ? Math.floor(time * 4 * n) / (4 * n) : time) * 2 * Math.PI);
    return positive ? Math.abs(s) : s;
  }

  stop() {
    if (this.timer) cancelAnimationFrame(this.timer);
    this.timer = null;
    if (this.moving?.length) {
      this._phase(1);
      this.render();
    }
  }

  get playing() {
    return Boolean(this.timer);
  }

  _phase(factor) {
    for (const move of this.moving) move(factor);
  }

  // --- drawing
  _in(p) {
    return [p[0] - this.middle[0], p[1] - this.middle[1], p[2] - this.middle[2]];
  }

  // points: two for each segment; colors: one for each point, or one for all
  _lines(points, color, width, { opacity = 1, group = this.drawn } = {}) {
    if (!points.length) return null;
    const each = Array.isArray(color), geometry = new LineSegmentsGeometry().setPositions(points.flatMap((p) => this._in(p)));
    if (each) geometry.setColors(color.flat());
    const material = new LineMaterial({ color: each ? "#ffffff" : color, vertexColors: each, linewidth: width * this.look.line, transparent: opacity < 1, opacity });
    const lines = new LineSegments2(geometry, material);
    lines.frustumCulled = false;
    group.add(lines);
    return lines;
  }

  _mesh(points, material, index = null, uv = null, group = this.drawn) {
    if (!points.length) return null;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(points.flatMap((p) => this._in(p)), 3));
    if (index) geometry.setIndex(index);
    if (uv) geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    if (!index) geometry.computeVertexNormals();
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    group.add(mesh);
    return mesh;
  }

  _dots(points, color, size, group = this.drawn) {
    if (!points.length) return null;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(points.flatMap((p) => this._in(p)), 3));
    const dots = new THREE.Points(geometry, new THREE.PointsMaterial({ color, size, sizeAttenuation: false,
      map: this.dot, alphaTest: 0.5 }));
    dots.frustumCulled = false;
    dots.renderOrder = 2;
    group.add(dots);
    return dots;
  }

  _fill(color, opacity) {
    return new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, transparent: opacity < 1, opacity, depthWrite: opacity === 1,
      polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  }

  _corners(shell) {
    return this.model.shells[shell].nodes.map((n) => this.model.nodes[n]);
  }

  _color(kind, name) {
    const { frames, shells, sections, shell_sections: slabs } = this.model, by = this.options.color_by;
    if (by === "white") return kind === "shell" ? this.ink.whiteShell : this.ink.whiteFrame;
    if (by === "objects") return kind === "frame" ? this.ink.frames : this.ink.areas;
    const look = this.look, list = kind === "frame" ? look.sections : look.shells, object = (kind === "frame" ? frames : shells)[name];
    if (by === "groups") {
      const group = this.model.groups[kind][name];
      return group === undefined ? this.ink.noGroup : look.sections[group % look.sections.length];
    }
    return list[(by === "materials" ? object.material : (kind === "frame" ? sections : slabs).indexOf(object.section)) % list.length];
  }

  // Grid lines: in the 3D view at every level, with labels at the lowest; in a plane with its own two directions
  _drawGrid() {
    const { x, y, z } = this.grid, out = 0.06 * this.model.size, lines = [], axis = this.axis;
    if (!x.length || !y.length || !z.length) return;
    const label = (p, text) => this.labels.push({ p, text, color: "#2F5D8A", box: true });
    const first = (g) => g[0][0], last = (g) => g.at(-1)[0];
    if (axis === null) {
      for (const [h] of z) {
        for (const [v] of x) lines.push([v, first(y), h], [v, last(y), h]);
        for (const [v] of y) lines.push([first(x), v, h], [last(x), v, h]);
      }
      for (const [v, text] of x) label([v, first(y) - out, first(z)], text);
      for (const [v, text] of y) label([first(x) - out, v, first(z)], text);
    } else {
      const value = this.levels[this.level][0], [A, B] = [[y, z], [x, z], [x, y]][axis];
      const at = (a, b) => [[value, a, b], [a, value, b], [a, b, value]][axis];
      for (const [a, text] of A) {
        lines.push(at(a, first(B) - 0.6 * out), at(a, last(B) + 0.6 * out));
        label(at(a, last(B) + out), text);
      }
      for (const [b, text] of B) {
        lines.push(at(first(A) - 0.6 * out, b), at(last(A) + 0.6 * out, b));
        label(at(first(A) - out, b), text);
      }
    }
    this._lines(lines, this.look.colors.guides, 1, { opacity: axis === null ? 0.55 : 0.9 });
  }

  // Show Bounding Plane: [axis, coordinate] of the plans and elevations that are open
  _drawPlanes(planes) {
    const [low, high] = this.bounds, room = 0.04 * Math.hypot(...low.map((v, k) => high[k] - v)), small = low.map((v) => v - room), large = high.map((v) => v + room);
    for (const [axis, value] of planes) {
      const [u] = [0, 1, 2].filter((k) => k !== axis), a = small.with(axis, value), c = large.with(axis, value), corners = [a, a.with(u, c[u]), c, c.with(u, a[u])];
      this._mesh(corners, this._fill(this.ink.plane, 0.08), this._quads(1)).renderOrder = 1;
      this._lines(this._edges(corners), this.ink.plane, 2);
    }
  }

  _drawModel(faded) {
    const { supports } = this.model, kind = this.result?.kind, { options, seen } = this;
    const solid = options.view_type === "extrude" && !faded;
    if (kind !== "deformed" || this.result.shadow) this._drawElements(faded, solid, kind);
    const joints = !options.joint_invisible && (kind !== "deformed" || this.result.shadow) ? seen.node.map(([, p]) => p) : [];
    this._dots(joints, faded ? this.ink.fadedNode : this.ink.points, seen.node.length < 150 ? 9 : 7);
    this._drawSupports(supports);
    const middle = (P) => P.reduce((a, p) => add(a, p, 1 / P.length), [0, 0, 0]);
    if (options.joint_labels) for (const [n, p] of seen.node) this.labels.push({ p, text: n, color: this.ink.nodeLabels, dy: -10 });
    const { frames, shells, link_names: links } = this.model;
    for (const [kindOf, name, color] of [["frame", (n) => frames[n].section, this.ink.frameLabels], ["shell", (n) => shells[n].section, this.ink.shellLabels], ["link", (n) => links[n], this.ink.linkLabels]]) {
      const [on, named] = [options[`${kindOf}_labels`], options[`${kindOf}_sections`]];
      if (on || named) for (const [n, P] of seen[kindOf]) this.labels.push({ p: middle(P), text: [on && n, named && name(n)].filter(Boolean).join(" "), color, dy: 0 });
    }
  }

  // A line, or the corners of a shell, after Shrink Objects
  _shrunk(P) {
    if (!this.options.shrink) return P;
    const middle = P.reduce((a, p) => add(a, p, 1 / P.length), [0, 0, 0]);
    return P.map((p) => add(middle, add(p, middle, -1), this.look.shrink));
  }

  _drawElements(faded, solid, kind) {
    const { options, seen, look, ink } = this, by = (items, color) => Map.groupBy(items, color), ratios = kind === "design" ? this.result.data.frames : null;
    const see = (color, opacity, flat) => ({ color, side: THREE.DoubleSide, transparent: opacity < 1, opacity, ...(flat ? { flatShading: true } : {}) });
    const body = (items, material) => {
      const names = items.map(([n]) => n);
      if (options.fill) this._mesh(this._solids(names), material);
      if (options.edges || !options.fill) this._lines(names.flatMap((n) => this._outlines(n)), options.fill ? ink.frame_edges : material.color.getStyle(), 1);
    };
    if (ratios) for (const items of by(seen.frame, ([n]) => `${ratios[n].color} ${ratios[n].wide}`).values()) {
      const { color, wide } = ratios[items[0][0]];
      // flat light, so that the colours are those of the legend
      if (solid) body(items, new THREE.MeshBasicMaterial(see(color, 1)));
      this._lines(items.flatMap(([, P]) => this._shrunk(P)), color, wide ? 7 : 5);
    }
    else for (const [color, items] of faded ? [[ink.shadow, seen.frame]] : by(seen.frame, ([n]) => this._color("frame", n))) {
      if (solid) body(items, new THREE.MeshLambertMaterial(see(color, look.opacity.line, true)));
      this._lines(items.flatMap(([, P]) => this._shrunk(P)), color, solid ? 1 : faded ? 2 : 3, { opacity: look.opacity.line });
    }
    const link = faded ? ink.shadow : options.color_by === "white" ? ink.whiteFrame : ink.links;
    this._lines(seen.link.flatMap(([, P]) => P), link, faded ? 2 : 3, { opacity: look.opacity.line });
    this._dots(seen.link.map(([, [a, b]]) => add(a, add(b, a, -1), 0.5)), link, 9);
    if (kind === "contour") return;
    faded ||= Boolean(ratios) || kind === "loads";
    for (const [color, items] of faded ? [[ink.fadedShell, seen.shell]] : by(seen.shell, ([n]) => this._color("shell", n))) {
      const thick = solid && !faded, parts = items.map(([n, P]) => [n, this._shrunk(P)]), corners = parts.flatMap(([n, P]) => (thick ? this._slab(n, P) : P));
      if (options.fill) this._mesh(corners, thick ? new THREE.MeshLambertMaterial(see(color, look.opacity.solid, true)) : this._fill(color, faded ? 0.35 : look.opacity.area), this._quads(corners.length / 4));
      if (options.edges || !options.fill) this._lines(this._edges(corners), options.fill ? (faded ? ink.shadow : ink.area_edges) : color, 1);
    }
  }

  // The six faces of a shell with its thickness
  _slab(name, P) {
    const [a, b] = [add(P[2], P[0], -1), add(P[3], P[1], -1)], n = new THREE.Vector3(...a).cross(new THREE.Vector3(...b)).normalize().toArray(), t = this.model.shells[name].thickness / 2;
    const [top, low] = [t, -t].map((f) => P.map((p) => add(p, n, f)));
    return [...top, ...low, ...[0, 1, 2, 3].flatMap((k) => [low[k], low[(k + 1) % 4], top[(k + 1) % 4], top[k]])];
  }

  // A point of the body of a frame after Shrink Objects: nearer to the middle, along the frame only
  _along(name) {
    if (!this.options.shrink) return (p) => p;
    const [a, b] = this.model.frames[name].nodes.map((n) => this.model.nodes[n]), d = add(b, a, -1), long = d[0] * d[0] + d[1] * d[1] + d[2] * d[2], middle = add(a, d, 0.5), less = this.look.shrink - 1;
    return (p) => { const q = add(p, middle, -1); return add(p, d, (less * (q[0] * d[0] + q[1] * d[1] + q[2] * d[2])) / long); };
  }

  // The edges of the body of a frame, two points for each
  _outlines(name) {
    const at = this._along(name);
    return this.model.frames[name].solids.flatMap(({ points, faces }) => faces.flatMap((face) => face.flatMap((i, k) => [at(points[i]), at(points[face[(k + 1) % face.length]])])));
  }

  _quads(n) {
    return Array.from({ length: n }, (_, k) => QUAD.map((i) => 4 * k + i)).flat();
  }

  _edges(corners) {
    return corners.flatMap((p, k) => [p, corners[k % 4 === 3 ? k - 3 : k + 1]]);
  }

  // Triangles of frames with their sections. An end of a section can have inner corners, so it is divided by three.js.
  _solids(names) {
    const out = [];
    for (const n of names) for (const { points, faces } of this.model.frames[n].solids) for (const face of faces) {
      const at = this._along(n), P = face.map((i) => at(points[i]));
      if (P.length === 4) {
        out.push(...QUAD.map((i) => P[i]));
        continue;
      }
      const [a, b, c] = [P[0], P[1], P[Math.floor(P.length / 2)]].map((p) => new THREE.Vector3(...p));
      const u = b.clone().sub(a).normalize(), v = c.clone().sub(a);
      v.addScaledVector(u, -v.dot(u)).normalize();
      const flat = P.map((p) => { const d = new THREE.Vector3(...p).sub(a); return new THREE.Vector2(d.dot(u), d.dot(v)); });
      for (const t of THREE.ShapeUtils.triangulateShape(flat, [])) out.push(...t.map((i) => P[i]));
    }
    return out;
  }

  _drawSupports(supports) {
    const s = this.symbol;
    const shapes = {
      fixed: () => [new THREE.BoxGeometry(2.2 * s, 2.2 * s, 0.6 * s), -0.5 * s], roller: () => [new THREE.SphereGeometry(0.6 * s, 16, 12), -0.6 * s],
      pinned: () => [new THREE.ConeGeometry(0.9 * s, 1.5 * s, 16).rotateX(Math.PI / 2), -0.75 * s],
      spring: () => [new THREE.SphereGeometry(0.45 * s, 16, 12), -0.45 * s],
    };
    const springs = new Set(this.options.joint_springs ? this.model.springs : []);
    for (const [kind, shape] of Object.entries(shapes)) {
      const names = this.seen.node.map(([n]) => n).filter((n) => (kind === "spring" ? springs.has(n) : this.options.joint_restraints && supports[n] === kind));
      if (!names.length) continue;
      const [geometry, down] = shape();
      const mesh = new THREE.InstancedMesh(geometry, new THREE.MeshLambertMaterial({ color: kind === "spring" ? this.ink.springs : this.ink.restraints }), names.length);
      names.forEach((n, k) => {
        const [x, y, z] = this._in(this.model.nodes[n]);
        mesh.setMatrixAt(k, new THREE.Matrix4().makeTranslation(x, y, z + down));
      });
      mesh.frustumCulled = false;
      this.drawn.add(mesh);
    }
  }

  // Arrows from points, each with its direction and length. tip, radius, shaft: parts of the length
  _arrows(starts, arrows, color, tip = 0.3, radius = 0.1, shaft = 0.03) {
    if (!starts.length) return;
    const material = new THREE.MeshLambertMaterial({ color }), up = new THREE.Vector3(0, 1, 0);
    const parts = [new THREE.CylinderGeometry(shaft, shaft, 1 - tip, 8).translate(0, (1 - tip) / 2, 0), new THREE.ConeGeometry(radius, tip, 12).translate(0, 1 - tip / 2, 0)];
    for (const geometry of parts) {
      const mesh = new THREE.InstancedMesh(geometry, material, starts.length);
      starts.forEach((p, k) => {
        const v = new THREE.Vector3(...arrows[k]), long = v.length(), turn = new THREE.Quaternion().setFromUnitVectors(up, v.divideScalar(long));
        mesh.setMatrixAt(k, new THREE.Matrix4().compose(new THREE.Vector3(...this._in(p)), turn, new THREE.Vector3(long, long, long)));
      });
      mesh.frustumCulled = false;
      this.drawn.add(mesh);
    }
  }

  // Instances of one shape at points
  _symbols(points, geometry, color) {
    if (!points.length) return;
    const mesh = new THREE.InstancedMesh(geometry, new THREE.MeshLambertMaterial({ color, side: THREE.DoubleSide }), points.length);
    points.forEach((p, k) => mesh.setMatrixAt(k, new THREE.Matrix4().makeTranslation(...this._in(p))));
    mesh.frustumCulled = false;
    this.drawn.add(mesh);
  }

  // The loads of a case, or the reactions: numbers, arrows and texts of engine.py
  _drawLoads(kind) {
    const { data } = this.result, loads = kind === "loads", s = this.symbol;
    if (loads && data.names === this.names()) this._drawLoadContours(data.contours);
    this._arrows(data.starts, data.arrows, loads ? this.ink.loads : this.ink.reactions, 0.3, 0.1, loads ? 0.03 : 0.035);
    if (loads) {
      this._lines(data.lines.flatMap((P) => P.slice(1).flatMap((p, k) => [P[k], p])), this.ink.loads, 1.5);
      this._symbols(data.moments, new THREE.RingGeometry(0.9 * s, 1.3 * s, 24).rotateX(Math.PI / 2), this.ink.moments);
    }
    const color = loads ? (this.result.range ? this.ink.contourLabels : this.ink.loadLabels) : this.ink.reactionLabels;
    for (const [p, text] of data.labels) this.labels.push({ p, text, color, dy: 0 });
  }

  _drawLoadContours(contours) {
    const names = Object.keys(contours);
    if (!names.length) return;
    const place = this._range(names.flatMap((n) => contours[n]), this.result.limits), corners = names.flatMap((n) => this._corners(n));
    this._mesh(corners, this._palette("shell_contours").material, this._quads(names.length), names.flatMap((n) => contours[n]).flatMap((v) => [place(v), 0.5]));
    if (this.options.edges) this._lines(this._edges(corners), "#666666", 0.7);
  }

  // What Display > Assigned to the Model shows
  _drawAssigned() {
    const { options, seen, model } = this, { assigned, axes } = model, s = this.symbol;
    const frames = new Set(seen.frame.map(([n]) => n)), nodes = new Map(seen.node), of = (table) => Object.keys(table).filter((n) => frames.has(n)).flatMap((n) => table[n]);
    if (options.frame_end_offsets) this._lines(of(assigned.offsets), this.ink.offsets, 7);
    if (options.frame_releases) {
      const marks = of(assigned.releases);
      this._symbols(marks.map(([p]) => p), new THREE.SphereGeometry(0.35 * s, 12, 8), this.ink.releases);
      if (marks.length <= 30) for (const [p, text] of marks) this.labels.push({ p: add(p, [0, 0, 0.8 * s]), text, color: this.ink.releaseLabels, dy: 0 });
    }
    if (options.joint_diaphragms) {
      const star = (names) => { const P = names.map((n) => nodes.get(n)), c = P.reduce((a, p) => add(a, p, 1 / P.length), [0, 0, 0]); return P.flatMap((p) => [c, p]); };
      const whole = (names) => names.length && names.every((n) => nodes.has(n));
      this._lines(assigned.floors.filter((f) => whole(f.nodes)).flatMap((f) => star(f.ends)), this.ink.floors, 1);
      this._lines(assigned.constraints.filter(whole).flatMap(star), this.ink.constraints, 2);
    }
    const shown = axes ? [...(options.frame_local_axes ? seen.frame.map(([n]) => axes.frame[n]) : []), ...(options.shell_local_axes ? seen.shell.map(([n]) => axes.shell[n]) : [])] : [];
    [this.ink.axis1, this.ink.axis2, this.ink.axis3].forEach((color, k) => this._arrows(shown.map(([c]) => c), shown.map(([, R, long]) => R[k].map((v) => v * long)), color, 0.25, 0.08, 0.03));
    for (const kind of ["frame", "shell"]) for (const [n, P] of seen[kind]) {
      const own = assigned.texts[kind][n], text = own && Object.keys(own).filter((o) => options[o]).map((o) => own[o]).join(", ");
      if (text) this.labels.push({ p: add(P.reduce((a, p) => add(a, p, 1 / P.length), [0, 0, 0]), [0, 0, -0.8 * s]), text, color: this.ink.assigned, dy: 0 });
    }
  }

  // Smallest and largest value, and the place of a value between them from 0 to 1. limits: those of the result window, or null
  _range(values, limits) {
    let low = Infinity, high = -Infinity;
    for (const v of limits ?? values) {
      low = Math.min(low, v);
      high = Math.max(high, v);
    }
    this.result.range = values.length ? [low, high] : null;
    return (v) => (high > low ? Math.min(1, Math.max(0, (v - low) / (high - low))) : 0.5);
  }

  // The colours of the values, for the drawing and for the bar
  _palette(key) {
    const { own, steps } = this.look.contours[key], map = own ? steps : key === "contours" ? this.style.turbo : RDYLBU;
    const list = this.result.continuous ? colors(map, SMOOTH) : steps;
    this.result.colors = list;
    const texture = new THREE.DataTexture(new Uint8Array(list.flatMap((c) => [...c, 255])), list.length, 1);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.needsUpdate = true;
    return { material: new THREE.MeshBasicMaterial({ map: texture, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 }),
      at: (place) => list[Math.min(list.length - 1, Math.floor(place * list.length))] };
  }

  _drawDeformed() {
    const { data, contours, limits } = this.result, { nodes, shells } = this.model;
    const frames = this.seen.frame.map(([n]) => data.frames[n]), shellNodes = this.seen.shell.flatMap(([n]) => shells[n].nodes);
    // the automatic scale is for what this window shows: data.scale belongs to the largest displacement of the model
    const moves = [...frames.flatMap((f) => f.moved), ...[...shellNodes, ...this.seen.node.map(([n]) => n)].map((n) => data.nodes[n])];
    const scale = this.result.scale = this.result.userScale ?? data.scale * this._share(data.largest, moves.map((u) => Math.hypot(...u)));
    const place = this._range([...frames.flatMap((f) => f.values), ...shellNodes.map((n) => data.values[n])], limits);
    const palette = this._palette("contours");
    if (!contours) this.result.range = null;
    const color = (v) => {
      const c = new THREE.Color().setRGB(...palette.at(place(v)).map((x) => x / 255), THREE.SRGBColorSpace);
      return [c.r, c.g, c.b];
    };
    const pairs = (rows) => rows.slice(1).flatMap((r, k) => [rows[k], r]);
    const line = (factor) => frames.flatMap((f) => pairs(f.base.map((p, k) => add(p, f.moved[k], factor))));
    const corner = (factor) => shellNodes.map((n) => add(nodes[n], data.nodes[n], factor));
    const follow = (geometry, points) => this.moving.push((t) => geometry.setPositions(points(t * scale).flatMap((p) => this._in(p))));
    const lines = this._lines(line(scale), contours ? frames.flatMap((f) => pairs(f.values.map(color))) : C.frames, 4);
    if (lines) follow(lines.geometry, line);
    const moved = (dots, points) => dots && this.moving.push((t) => {
      dots.geometry.attributes.position.array.set(points(t * scale).flatMap((p) => this._in(p)));
      dots.geometry.attributes.position.needsUpdate = true;
    });
    const joints = (factor) => this.seen.node.map(([n, p]) => add(p, data.nodes[n], factor));
    if (!this.options.joint_invisible) moved(this._dots(joints(scale), this.ink.points, 7), joints);
    const mesh = this._mesh(corner(scale), contours ? palette.material : this._fill(this.ink.areas, this.look.opacity.area), this._quads(this.seen.shell.length),
      shellNodes.flatMap((n) => [place(data.values[n]), 0.5]));
    if (!mesh) return;
    moved(mesh, corner);
    follow(this._lines(this._edges(corner(scale)), "#555555", 1).geometry, (factor) => this._edges(corner(factor)));
  }

  // How much larger the results are drawn because the largest one is not in this window
  _share(largest, values) {
    const here = values.reduce((a, v) => Math.max(a, Math.abs(v)), 0);
    return here > 0 ? largest / here : 1;
  }

  // style: "fill" or "outline"; step: "both" curves of an envelope, "max" or "min"
  _drawDiagram() {
    const { data, values: show, step, style } = this.result, fills = { positive: [], negative: [] }, outline = [], small = 1e-6 * data.largest;
    const frames = this.seen.frame.filter(([n]) => data.frames[n]), seen = frames.flatMap(([n]) => data.frames[n].values.flat()), banded = [];
    const without = this.seen.frame.map(([n]) => n).filter((n) => !data.frames[n]);
    data.notes = without.length ? [`${data.title}: not available for ${without.length} frames without a diagram (${without.slice(0, 4).join(", ")}${without.length > 4 ? " ..." : ""}): no such point, or no dimensions of the section`] : [];
    const scale = this.result.scale = this.result.userScale === null ? this._share(data.largest, seen) : this.result.userScale / data.scale;
    for (const [name] of frames) {
      const f = data.frames[name], shown = new Set(), direction = f.directions[this.view];
      const label = (curve, k) => {
        const v = used[curve][k], text = v.toFixed(6);
        if (Math.abs(v) <= small || shown.has(text)) return;
        shown.add(text);
        this.labels.push({ p: curves[curve][k], text: short(v), color: this.ink.values, dy: 0, weight: Math.abs(v) });
      };
      const used = f.values.length < 2 || step === "both" ? f.values : [f.values[step === "max" ? 0 : 1]];
      const curves = used.map((values) => f.base.map((p, k) => add(p, direction, scale * values[k])));
      curves.forEach((curve, c) => {
        const values = used[c];
        this.diagrams.push({ name, x: f.x, base: f.base, curve });
        for (let k = 0; k + 1 < curve.length; k++) {
          const quad = [f.base[k], f.base[k + 1], curve[k + 1], curve[k]];
          if (style === "contours") banded.push([quad, [values[k], values[k + 1], values[k + 1], values[k]]]);
          else if (style !== "outline") fills[values[k] + values[k + 1] >= 0 ? "positive" : "negative"].push(...quad);
          outline.push(curve[k], curve[k + 1]);
        }
        outline.push(f.base[0], curve[0], f.base.at(-1), curve.at(-1));
      });
      if (!show) continue;
      const all = used.flatMap((values, c) => values.map((v, k) => [v, c, k])).sort((a, b) => a[0] - b[0]);
      for (const [, c, k] of [all.at(-1), all[0]]) label(c, k);
      for (const k of [0, f.x.length - 1]) used.forEach((_, c) => label(c, k));
    }
    if (banded.length) {
      const values = banded.flatMap(([, v]) => v), place = this._range(values, null);
      this._mesh(banded.flatMap(([quad]) => quad), this._palette("contours").material, this._quads(banded.length), values.flatMap((v) => [place(v), 0.5]));
    }
    for (const [kind, points] of Object.entries(fills)) this._mesh(points, this._fill(this.ink[kind], this.look.opacity.diagram), this._quads(points.length / 4));
    this._lines(outline, this.ink.outline, 1.5);
  }

  // The ratio next to each checked frame; in the 3D view not for many frames, as in the desktop program
  _drawRatios() {
    const { frames } = this.result.data, at = this.seen.frame.filter(([n]) => frames[n].label);
    this.result.data.notes = [];
    if (this.axis === null && at.length > 200) this.result.data.notes = ["Ratios are written in plan and elevation views (too many frames in 3D)"];
    else for (const [n, [a, b]] of at) this.labels.push({ p: add(a, add(b, a, -1), 0.5), text: frames[n].label, color: this.ink.ratioLabels, dy: 0, weight: parseFloat(frames[n].label) || 10 });
  }

  _drawContour() {
    const { data, limits } = this.result, names = this.seen.shell.map(([n]) => n);
    const values = names.flatMap((s) => data.shells[s]), place = this._range(values, limits), { shells } = this.model;
    let corners = names.flatMap((s) => this._corners(s));
    data.notes = [];
    if (data.nodes && names.length) {                       // on the deformed shape
      const moves = names.flatMap((s) => shells[s].nodes.map((n) => data.nodes[n])), scale = this.result.scale = data.scale * this._share(data.largest, moves.map((u) => Math.hypot(...u)));
      corners = corners.map((p, k) => add(p, moves[k], scale));
      data.notes = [`On the deformed shape, scale x${Number(scale.toPrecision(3))}`];
    }
    this._mesh(corners, this._palette("shell_contours").material, this._quads(names.length), values.flatMap((v) => [place(v), 0.5]));
    if (this.options.edges) this._lines(this._edges(corners), "#666666", 0.7);
  }

  _drawSelection() {
    clear(this.chosen);
    if (!this.model) return;
    const of = (kind) => this.seen[kind].filter(([n]) => this.selection.has(key(kind, n))).map(([, p]) => p), group = this.chosen;
    this._lines([...of("frame"), ...of("link")].flat(), this.ink.selection, 6, { group });
    const shells = of("shell").flat();
    this._mesh(shells, this._fill(this.ink.selection, this.look.opacity.selection), this._quads(shells.length / 4), null, group);
    this._lines(this._edges(shells), this.ink.selectionEdge, 1.5, { group });
    this._dots(of("node"), this.ink.selection, 15, group);
  }

  // --- camera: what it looks at, from where, and half the height that it sees there
  get camera() {
    return this.cameras[this.axis === null];
  }

  look_from(view) {
    this.eye = { to: new THREE.Vector3(), from: new THREE.Vector3(...DIRECTION[view]).normalize(), up: view === "XY" ? [0, 1, 0] : [0, 0, 1], half: 1 };
    this.fit();
  }

  // The whole model in the window, in the direction it is seen now: the sphere around it, as VTK does
  fit() {
    if (!this.model) return;
    const [low, high] = this.bounds, out = this.options.grid ? 0.06 * this.model.size : 0;
    // the labels of the grid stand before the lines of the lowest values, in a plane at its ends
    const edge = this.axis === null ? [[out, out, 0], [0, 0, 0]] : [[0, 1, 2].map((k) => (k === this.axis ? 0 : out)), [0, 1, 2].map((k) => (k === this.axis ? 0 : out))];
    const a = low.map((v, k) => v - edge[0][k]), b = high.map((v, k) => v + edge[1][k]);
    if (this.axis !== null) a[this.axis] = b[this.axis] = this.levels[this.level][0];
    this._see(a, b, this.axis === null ? 0.95 : 1);
    this.render();
  }

  _see(a, b, zoom) {
    const radius = Math.max(Math.hypot(...a.map((v, k) => b[k] - v)) / 2, 1e-6 * this.model.size), narrow = Math.min(1, this.aspect ?? 1);
    this.eye.to.set(...this._in(a.map((v, k) => (v + b[k]) / 2)));
    if (this.axis !== null) this.eye.half = radius / narrow / zoom;
    else {
      const t = Math.tan((ANGLE / 2) * (Math.PI / 180)), angle = Math.atan(t * narrow);
      this.eye.half = (radius / Math.sin(angle)) * t / zoom;
    }
  }

  // Bring points to the middle, large enough to see; the 3D view if they are not in this plane
  lookAt(points) {
    if (!points.length) return;
    if (!this._inPlane(points, this.model.cut)) this.setView("3D");
    this.rememberZoom();
    const end = (f) => [0, 1, 2].map((k) => points.reduce((v, p) => f(v, p[k]), points[0][k])), [low, high] = [end(Math.min), end(Math.max)];
    const half = Math.max(1.5 * Math.hypot(...low.map((v, k) => high[k] - v)), 0.15 * this.model.size) / 2, c = low.map((v, k) => (v + high[k]) / 2);
    this._see(c.map((v) => v - half), c.map((v) => v + half), 1);
    this.render();
  }

  // The camera as the desktop program keeps it in a saved view: place, point that it looks at, direction up, half the height that it sees, angle
  get seen_now() {
    const { to, from, up, half } = this.eye, focus = to.toArray().map((v, k) => v + this.middle[k]), far = this.axis === null ? half / Math.tan((ANGLE / 2) * (Math.PI / 180)) : 2 * this.model.size;
    return { view: this.view, position: add(focus, from.toArray(), far), focus, up, scale: half, angle: ANGLE, level: this.levels[this.level][0], limits: this.limits, options: this.options };
  }

  // saved: the same from engine.py, with the number of the grid line as level
  showSaved({ view, position, focus, scale, angle, parallel, level, limits, options }) {
    Object.assign(this, { view, level, limits, hidden: new Set() });
    Object.assign(this.options, options);
    this.zooms = [];
    this.pen.cancel();
    this.look_from(view);
    const from = new THREE.Vector3(...add(position, focus, -1)), far = from.length();
    Object.assign(this.eye, { to: new THREE.Vector3(...this._in(focus)), half: parallel ? scale : far * Math.tan((angle / 2) * (Math.PI / 180)) });
    if (view === "3D" && far > 0) this.eye.from = from.normalize();
    this.redraw();
  }

  rememberZoom() {
    this.zooms.push({ ...this.eye, to: this.eye.to.clone(), from: this.eye.from.clone() });
    this.zooms.splice(0, this.zooms.length - 30);
  }

  previousZoom() {
    const eye = this.zooms.pop();
    if (!eye) return false;
    this.eye = eye;
    this.render();
    return true;
  }

  // factor > 1 makes the model larger; the point of the window at x, y stays where it is
  zoom(factor, x = this.width / 2, y = this.height / 2) {
    const before = this._offset(x, y);
    this.eye.half /= factor;
    this.eye.to.add(before.multiplyScalar(1 - 1 / factor));
    this.render();
  }

  zoomTo(x1, y1, x2, y2) {
    this.rememberZoom();
    this.eye.to.add(this._offset((x1 + x2) / 2, (y1 + y2) / 2));
    this.eye.half /= Math.min(this.width / Math.max(Math.abs(x2 - x1), 1), this.height / Math.max(Math.abs(y2 - y1), 1));
    this.render();
  }

  // From the middle of the window to a point of it, in the plane through the middle of what is seen
  _offset(x, y) {
    const { right, up } = this._frame(), pixel = (2 * this.eye.half) / this.height;
    return right.multiplyScalar((x - this.width / 2) * pixel).add(up.multiplyScalar((this.height / 2 - y) * pixel));
  }

  _frame() {
    const { from } = this.eye, right = new THREE.Vector3(...this.eye.up).cross(from).normalize();
    return { right, up: from.clone().cross(right) };
  }

  pan(dx, dy) {
    this.eye.to.sub(this._offset(this.width / 2 + dx, this.height / 2 + dy));
    this.render();
  }

  // As if the mouse held the model; the Z axis stays upright
  turn(dx, dy) {
    if (this.axis !== null) return;
    const { from } = this.eye, degree = Math.PI / 180, around = Math.atan2(from.y, from.x) - dx * TURN * degree;
    const high = Math.max(-89 * degree, Math.min(89 * degree, Math.asin(Math.max(-1, Math.min(1, from.z))) + dy * TURN * degree));
    from.set(Math.cos(high) * Math.cos(around), Math.cos(high) * Math.sin(around), Math.sin(high));
    this.render();
  }

  _aim() {
    const { camera, eye } = this, size = this.model?.size ?? 1, flat = this.axis !== null;
    const far = flat ? 4 * size : eye.half / Math.tan((ANGLE / 2) * (Math.PI / 180));
    camera.up.set(...eye.up);
    camera.position.copy(eye.to).addScaledVector(eye.from, far);
    camera.lookAt(eye.to);
    camera.near = flat ? 0.01 * size : Math.max(far - 2 * size - eye.to.length(), 1e-3 * far);
    camera.far = flat ? 8 * size : far + 2 * size + eye.to.length();
    if (flat) Object.assign(camera, { left: -eye.half * this.aspect, right: eye.half * this.aspect, top: eye.half, bottom: -eye.half });
    else camera.aspect = this.aspect;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    this.sun.position.copy(camera.position);
    this.sun.target.position.copy(eye.to);
  }

  _resize() {
    const { clientWidth: w, clientHeight: h } = this.element, ratio = this.renderer.getPixelRatio();
    if (!w || !h) return;
    const first = !this.width;
    Object.assign(this, { width: w, height: h, aspect: w / h });
    this.renderer.setSize(w, h);
    Object.assign(this.overlay, { width: w * ratio, height: h * ratio });
    Object.assign(this.overlay.style, { width: `${w}px`, height: `${h}px` });
    if (first) this.fit();
    this.render();
  }

  // Pixels from the top left corner of the view, and the depth
  screen(p) {
    const v = new THREE.Vector3(...this._in(p)).project(this.camera);
    return [((v.x + 1) / 2) * this.width, ((1 - v.y) / 2) * this.height, v.z];
  }

  // Pixels from a place of the window to the segment a-b
  distance(at, a, b) {
    return near(at, this.screen(a), this.screen(b))[0];
  }

  // Is a place of the window inside a polygon of the model?
  inside(at, polygon) {
    return insidePolygon(at, polygon.map((p) => this.screen(p)));
  }

  // The line of sight through a place of the window: a point and the direction
  sight(x, y) {
    const [a, b] = [-1, 1].map((z) => new THREE.Vector3((2 * x) / this.width - 1, 1 - (2 * y) / this.height, z).unproject(this.camera));
    return [[a.x, a.y, a.z].map((v, k) => v + this.middle[k]), b.sub(a).normalize().toArray()];
  }

  setMode(mode) {
    this.mode = mode;
    this.measured = null;
    this.pen.cancel();
  }

  render() {
    if (!this.width) return;
    this._aim();
    this.renderer.render(this.scene, this.camera);
    const ink = this.overlay.getContext("2d"), ratio = this.renderer.getPixelRatio();
    ink.setTransform(ratio, 0, 0, ratio, 0, 0);
    ink.clearRect(0, 0, this.width, this.height);
    if (!this.model) return;
    const size = 12 * this.look.font, high = Math.round(size);
    ink.font = `${size}px "Segoe UI", system-ui, sans-serif`;
    ink.textAlign = "center";
    ink.textBaseline = "middle";
    ink.lineWidth = 3;
    ink.strokeStyle = `${this.look.ground[0]}D9`;
    // A label that would cover another one is left out, the largest values come first. Zoom in to see the others.
    const taken = new Set();
    if (!this.playing) for (const { p, text, color, dy } of this.labels.filter((l) => !l.box).sort((a, b) => (b.weight ?? 0) - (a.weight ?? 0))) {
      const [x, y] = this.screen(p);
      if (x < 0 || y < 0 || x > this.width || y > this.height) continue;
      const rows = text.split("\n"), half = Math.max(...rows.map((t) => ink.measureText(t).width)) / 2 + 2, cells = [];
      for (let i = Math.floor((x - half) / 8); i <= (x + half) / 8; i++) for (let j = 0; j <= rows.length; j++) cells.push(`${i},${Math.floor((y + dy - high / 2) / high) + j}`);
      if (cells.some((c) => taken.has(c))) continue;
      cells.forEach((c) => taken.add(c));
      ink.fillStyle = color;
      rows.forEach((t, k) => {
        ink.strokeText(t, x, y + dy + high * k);
        ink.fillText(t, x, y + dy + high * k);
      });
    }
    for (const { p, text, color } of this.labels.filter((l) => l.box)) {
      const [x, y] = this.screen(p), half = ink.measureText(text).width / 2 + 4;
      ink.fillStyle = "rgba(255,255,255,0.9)";
      ink.beginPath();
      ink.roundRect(x - half, y - size * 0.75, 2 * half, size * 1.4, 3);
      ink.fill();
      ink.fillStyle = color;
      ink.fillText(text, x, y);
    }
    if (this.measured) this._measure(ink, size);
    this._axes(ink);
    if (this.seen) this.pen.paint(ink);
    if (!this.band) return;
    const [x1, y1, x2, y2] = this.band;
    ink.lineWidth = 1;
    ink.strokeStyle = "#2F5D8A";
    ink.fillStyle = "rgba(47,93,138,0.12)";
    ink.setLineDash(x2 < x1 ? [5, 4] : []);
    ink.fillRect(x1, y1, x2 - x1, y2 - y1);
    ink.strokeRect(x1, y1, x2 - x1, y2 - y1);
    ink.setLineDash([]);
  }

  // What Measure has found, at the lower right
  _measure(ink, size) {
    ink.textAlign = "right";
    ink.fillStyle = this.ink.measured;
    this.measured.toReversed().forEach((t, k) => {
      ink.strokeText(t, this.width - 10, this.height - 14 - 1.35 * size * k);
      ink.fillText(t, this.width - 10, this.height - 14 - 1.35 * size * k);
    });
    ink.textAlign = "center";
  }

  // Draw something on paper: with the colours and lines of the printer. Afterwards the view is as before
  printed(work, data = null) {
    const { result } = this;
    this.paper = true;
    if (data) this.result = { ...result, data };
    try {
      this.redraw();
      return work();
    } finally {
      this.paper = false;
      this.result = result;
      this.redraw();
    }
  }

  // The view as a picture: background, drawing, labels, title, legend and notes. legend: [[color, text]] from the top; whole: its colors touch
  picture(title, { legend = null } = {}) {
    const canvas = document.createElement("canvas"), { width, height } = this.overlay, ink = canvas.getContext("2d"), ratio = this.renderer.getPixelRatio();
    Object.assign(canvas, { width, height });
    const ground = ink.createLinearGradient(0, height, 0, 0);
    ground.addColorStop(0, this.look.ground[0]);
    ground.addColorStop(1, this.look.ground[1]);
    ink.fillStyle = ground;
    ink.fillRect(0, 0, width, height);
    this.render();
    ink.drawImage(this.renderer.domElement, 0, 0);
    ink.drawImage(this.overlay, 0, 0);
    ink.fillStyle = this.ink.title;
    ink.font = `${15 * ratio * this.look.title}px "Segoe UI", system-ui, sans-serif`;
    ink.fillText(title, 10 * ratio, 22 * ratio);
    ink.scale(ratio, ratio);
    ink.font = '12px "Segoe UI", system-ui, sans-serif';
    (this.result?.data.notes ?? []).toReversed().forEach((t, k) => ink.fillText(t, this.width - 8 - ink.measureText(t).width, this.height - 10 - 15 * k));
    if (!legend) return canvas;
    const { title: head, rows, whole } = legend, high = whole ? 13 : 18, wide = Math.max(ink.measureText(head).width, ...rows.map(([, t]) => 26 + ink.measureText(t).width)) + 16;
    ink.fillStyle = "#FFFFFF";
    ink.strokeStyle = "#9AA8B8";
    ink.fillRect(10, 36, wide, rows.length * high + 32);
    ink.strokeRect(10, 36, wide, rows.length * high + 32);
    ink.fillStyle = "#102030";
    ink.fillText(head, 18, 52);
    rows.forEach(([color, text], k) => {
      const y = 60 + k * high;
      ink.fillStyle = color;
      ink.fillRect(18, y, 16, whole ? high : high - 5);
      ink.fillStyle = "#102030";
      ink.fillText(text, 42, y + 10);
    });
    return canvas;
  }

  _axes(ink) {
    const inverse = new THREE.Matrix3().setFromMatrix4(this.camera.matrixWorldInverse), x0 = 62, y0 = this.height - 72;
    ink.lineWidth = 2;
    ink.font = 'italic bold 12px "Segoe UI", system-ui, sans-serif';
    const arrows = [["X", [1, 0, 0], "#FF7F50"], ["Y", [0, 1, 0], "#3CB371"], ["Z", [0, 0, 1], "#0000FF"]]
      .map(([name, d, color]) => [name, new THREE.Vector3(...d).applyMatrix3(inverse), color]).sort((a, b) => a[1].z - b[1].z);
    for (const [name, v, color] of arrows) {
      const long = Math.hypot(v.x, v.y), [x, y] = [x0 + 34 * v.x, y0 - 34 * v.y];
      ink.strokeStyle = ink.fillStyle = color;
      ink.beginPath();
      if (long < 0.05) ink.arc(x0, y0, 3.5, 0, 2 * Math.PI);
      else {
        const [u, w] = [v.x / long, -v.y / long];
        ink.moveTo(x0, y0);
        ink.lineTo(x, y);
        ink.stroke();
        ink.beginPath();
        ink.moveTo(x + 3 * u, y + 3 * w);
        ink.lineTo(x - 6 * u - 3 * w, y - 6 * w + 3 * u);
        ink.lineTo(x - 6 * u + 3 * w, y - 6 * w - 3 * u);
      }
      ink.fill();
      ink.fillStyle = this.ink.axes;
      if (long < 0.05) ink.fillText(name, x0 + 7, y0 - 8);
      else ink.fillText(name, x + 9 * (v.x / long) + 2, y - 9 * (v.y / long));
    }
  }

  // --- mouse: left selects or draws (a drag: a box), right turns and shows information, middle moves, wheel zooms. Fingers: one turns or taps, two move and zoom
  _mouse() {
    const canvas = this.renderer.domElement, fingers = new Map();
    let down = null, wheel = 0;
    const at = (e) => { const box = canvas.getBoundingClientRect(); return [e.clientX - box.left, e.clientY - box.top]; };
    const turns = () => (this.axis === null ? "turn" : "pan");
    canvas.addEventListener("contextmenu", (e) => e.preventDefault());
    canvas.addEventListener("pointerdown", (e) => {
      this.events.activated(this);
      canvas.setPointerCapture(e.pointerId);
      e.preventDefault();
      const touch = e.pointerType === "touch", [x, y] = at(e);
      if (touch) fingers.set(e.pointerId, [x, y]);
      if (fingers.size > 1) {
        if (this.pen.drag) this.pen.cancel();
        down = null;
        this.band = null;
        return;
      }
      const left = { select: "box", zoom: "box", rotate: "turn" }[this.mode] ?? (BOX_MODES.includes(this.mode) ? "box" : "none");
      const held = this.mode === "reshape" && e.button === 0 && this.model ? this._nodeAt(x, y, touch ? 20 : this.look.pick + 1) : null;
      if (held) this.pen.grab(held);
      if (left === "turn" && e.button === 0 && this.axis !== null) this.setView("3D");
      down = { x, y, button: e.button, touch, moved: false, does: held ? "drag" : this.mode === "zoom" && e.button === 0 ? "box"
        : touch || e.button === 2 ? turns() : e.button === 1 ? (e.shiftKey ? turns() : "pan") : left };
    });
    canvas.addEventListener("pointermove", (e) => {
      const [x, y] = at(e);
      if (fingers.size > 1 && fingers.has(e.pointerId)) {
        const [[, other]] = [...fingers].filter(([id]) => id !== e.pointerId), last = fingers.get(e.pointerId);
        const far = (p) => Math.max(Math.hypot(p[0] - other[0], p[1] - other[1]), 20), middle = (p) => [(p[0] + other[0]) / 2, (p[1] + other[1]) / 2];
        fingers.set(e.pointerId, [x, y]);
        const [a, b] = [middle(last), middle([x, y])];
        this.pan(b[0] - a[0], b[1] - a[1]);
        this.zoom(far([x, y]) / far(last), ...b);
        return;
      }
      if (!down) {
        if (e.pointerType === "touch" || !this.model) return;
        if (DRAW_MODES.includes(this.mode)) this.pen.move(x, y);
        else this.events.hover(this, [x, y]);
        return;
      }
      if (!down.moved && Math.hypot(x - down.x, y - down.y) <= (down.touch ? 8 : 4)) return;
      if (!down.moved) Object.assign(down, { moved: true, last: [down.x, down.y] });
      const [dx, dy] = [x - down.last[0], y - down.last[1]];
      down.last = [x, y];
      if (down.does === "box") {
        this.band = [down.x, down.y, x, y];
        this.render();
      } else if (down.does === "drag") this.pen.move(x, y);
      else if (down.does !== "none") this[down.does](dx, dy);
    });
    const end = (e, cancelled) => {
      const press = down, [x, y] = at(e);
      fingers.delete(e.pointerId);
      down = null;
      this.band = null;
      if (press?.does === "drag") return cancelled || !press.moved ? this.pen.cancel() : this.pen.drop(x, y);
      if (!press || cancelled || !this.model) return this.render();
      if (press.moved && press.does !== "none") {
        if (press.does !== "box") return undefined;
        if (this.mode === "zoom") {
          this.zoomTo(press.x, press.y, x, y);
          return this.events.modeEnded();
        }
        this.render();
        if (this.mode !== "select") return this.pen.box(press.x, press.y, x, y);
        return this.events.boxed(this.objectsIn(press.x, press.y, x, y));
      }
      const draws = DRAW_MODES.includes(this.mode);
      if (draws && press.button === 0) return this.pen.click(x, y, (press.touch ? 2 : 1) * this.look.snap);
      if (press.button === 2 && this.mode !== "select") {                 // ends what is drawn, then the command
        if (this.pen.finish()) return undefined;
        return this.pen.busy ? this.pen.cancel() : this.events.modeEnded();
      }
      const object = this.objectAt(x, y, press.touch ? 16 : this.look.pick);
      if (press.button === 2 || press.touch) this.events.info(this, object);
      if (press.button === 0 && this.mode === "select") this.events.clicked(object);
      return undefined;
    };
    canvas.addEventListener("pointerup", (e) => end(e, false));
    canvas.addEventListener("pointercancel", (e) => end(e, true));
    canvas.addEventListener("pointerleave", () => { this.pen.leave(); this.events.hover(this, null); });
    canvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      if (!this.model) return;
      if (e.timeStamp - wheel > 800) this.rememberZoom();
      wheel = e.timeStamp;
      this.zoom(Math.exp(-Math.max(-60, Math.min(60, e.deltaMode ? 30 * e.deltaY : e.deltaY)) / 600), ...at(e));
    }, { passive: false });
  }

  _nodeAt(x, y, radius) {
    let best = null, limit = radius;
    for (const [name, p] of this.seen.node) {
      const [u, v] = this.screen(p), d = Math.hypot(u - x, v - y);
      if (d < limit) [best, limit] = [name, d];
    }
    return best;
  }

  // [kind, name] of the objects in a box. Drawn to the left: also those that only cross it
  objectsIn(x1, y1, x2, y2) {
    const cross = x2 < x1, [xa, xb] = [Math.min(x1, x2), Math.max(x1, x2)], [ya, yb] = [Math.min(y1, y2), Math.max(y1, y2)], out = [];
    const inside = (p) => { const [x, y] = this.screen(p); return x >= xa && x <= xb && y >= ya && y <= yb; };
    for (const kind of !this.options.joint_invisible ? ["node", "frame", "shell", "link"] : ["frame", "shell", "link"]) for (const [name, place] of this.seen[kind]) {
      const P = kind === "node" ? [place] : place;
      const sides = P.length < 2 ? [] : P.slice(P.length > 2 ? 0 : 1).map((p, k) => (P.length > 2 ? [p, P[(k + 1) % P.length]] : [P[0], p]));
      const hit = !cross || P.length < 2 ? P.every(inside) : sides.some(([a, b]) => Array.from({ length: 9 }, (_, k) => add(a, add(b, a, -1), k / 8)).some(inside))
        || (P.length > 2 && insidePolygon([(xa + xb) / 2, (ya + yb) / 2], P.map((p) => this.screen(p))));
      if (hit) out.push([kind, name]);
    }
    return out;
  }

  // Name, distance from end i, of the diagram at a point of the window
  diagramAt(at) {
    for (const { name, x: stations, base, curve } of this.diagrams) {
      const B = base.map((p) => this.screen(p)), C = curve.map((p) => this.screen(p));
      for (let k = 0; k + 1 < B.length; k++) {
        if (!insidePolygon(at, [B[k], B[k + 1], C[k + 1], C[k]])) continue;
        const [a, b] = [near(at, B[k], C[k])[0], near(at, B[k + 1], C[k + 1])[0]];
        return { kind: "frame", name, x: stations[k] + (a / Math.max(a + b, 1e-12)) * (stations[k + 1] - stations[k]) };
      }
    }
    return null;
  }

  // {kind, name}, for a frame with the distance x from end i; null if nothing is there
  objectAt(x, y, radius) {
    const at = [x, y], { nodes, shells } = this.model, diagram = this.result?.kind === "diagram";
    const S = new Map(), screen = (n) => S.get(n) ?? S.set(n, this.screen(nodes[n])).get(n);
    let best = null, limit = radius;
    if (!this.options.joint_invisible) for (const [name] of this.seen.node) {
      const p = screen(name), d = Math.hypot(p[0] - x, p[1] - y);
      if (d < limit) [best, limit] = [{ kind: "node", name }, d];
    }
    if (best && !diagram) return best;
    limit = radius;
    let line = null;
    for (const kind of ["frame", "link"]) for (const [name, [a, b]] of this.seen[kind]) {
      const names = kind === "frame" ? this.model.frames[name].nodes : this.model.links[name], [d, t] = near(at, ...(names.length > 1 ? names.map(screen) : [a, b].map((p) => this.screen(p))));
      if (d < limit) [line, limit] = [{ kind, name, x: t * Math.hypot(...a.map((v, k) => b[k] - v)) }, d];
    }
    if (line ?? best) return line ?? best;
    const on = this.diagramAt(at);
    if (on) return on;
    let depth = Infinity;
    for (const [name] of this.seen.shell) {
      const P = shells[name].nodes.map(screen), z = P.reduce((v, p) => v + p[2] / 4, 0), far = (p) => Math.hypot(p[0] - x, p[1] - y);
      if (z < depth && insidePolygon(at, P)) [best, depth] = [{ kind: "shell", name, node: P.reduce((m, p, k) => (far(p) < far(P[m]) ? k : m), 0) }, z];
    }
    return best;
  }
}

function clear(group) {
  for (const child of [...group.children]) {
    child.geometry.dispose();
    if (child.material.map && !child.isPoints) child.material.map.dispose();
    child.material.dispose();
    group.remove(child);
  }
}

// A ball with light from the front
function dotTexture() {
  const canvas = Object.assign(document.createElement("canvas"), { width: 64, height: 64 }), ink = canvas.getContext("2d");
  const light = ink.createRadialGradient(32, 32, 0, 32, 32, 31);
  light.addColorStop(0, "#ffffff");
  light.addColorStop(1, "#707070");
  ink.fillStyle = light;
  ink.arc(32, 32, 31, 0, 2 * Math.PI);
  ink.fill();
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

// The nearest place on a segment of the screen: [distance, share of the length]
function near([x, y], a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1], t = Math.min(1, Math.max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / Math.max(dx * dx + dy * dy, 1e-12)));
  return [Math.hypot(a[0] + t * dx - x, a[1] + t * dy - y), t];
}

function insidePolygon([x, y], polygon) {
  let odd = false;
  polygon.forEach(([x1, y1], k) => {
    const [x2, y2] = polygon[(k + 1) % polygon.length];
    if (y1 > y !== y2 > y && x1 + ((y - y1) * (x2 - x1)) / (y2 - y1) > x) odd = !odd;
  });
  return odd;
}
