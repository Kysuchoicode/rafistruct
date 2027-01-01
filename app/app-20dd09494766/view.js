// The 3D view. It draws the numbers of engine.py and calculates no results. Z is up, lengths are those of the model.
import * as THREE from "three";
import { OrbitControls } from "./three/controls/OrbitControls.js";
import { LineMaterial } from "./three/lines/LineMaterial.js";
import { LineSegments2 } from "./three/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "./three/lines/LineSegmentsGeometry.js";

// Colors of the desktop program (gui/colors.py)
const COLOR = {
  points: "#33414F", frames: "#2F5D8A", links: "#7D3C98", restraints: "#2E9E4F", springs: "#8E44AD", shadow: "#B0B8C0", areas: "#9EC5E8",
  areaEdges: "#7A8896", positive: "#3A7BC8", negative: "#D9534F", outline: "#203040", text: "#102030", selection: "#FFB000",
};
// The color map RdYlBu of ColorBrewer, from blue (smallest) to red (largest), in 14 bands as in the desktop program
const MAP = ["#313695", "#4575b4", "#74add1", "#abd9e9", "#e0f3f8", "#ffffbf", "#fee090", "#fdae61", "#f46d43", "#d73027", "#a50026"];
const BANDS = 14;
export const bands = Array.from({ length: BANDS }, (_, k) => {
  const at = (k / (BANDS - 1)) * (MAP.length - 1), i = Math.min(Math.floor(at), MAP.length - 2);
  const part = (color, j) => parseInt(color.slice(1 + 2 * j, 3 + 2 * j), 16);
  return [0, 1, 2].map((j) => Math.round(part(MAP[i], j) + (at - i) * (part(MAP[i + 1], j) - part(MAP[i], j))));
});
const VIEWS = { "3D": [-0.9, -1.3, 0.8], XY: [0, -1e-4, 1], XZ: [0, -1, 0], YZ: [1, 0, 0] };
const QUAD = [0, 1, 2, 0, 2, 3];

const add = (a, b, f = 1) => [a[0] + f * b[0], a[1] + f * b[1], a[2] + f * b[2]];

export function short(v) {
  const a = Math.abs(v);
  return a === 0 ? "0" : a >= 1000 || a < 0.01 ? String(Number(v.toPrecision(3))) : v.toFixed(2);
}

export class View {
  // picked(object): {kind, name, x?} of what was clicked, or null
  constructor(element, picked) {
    this.element = element;
    this.picked = picked;
    this.options = { extrude: false, nodes: false, frames: false, shells: false, values: true };
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setClearColor("#ffffff");
    this.overlay = document.createElement("canvas");            // labels and axes
    this.overlay.className = "overlay";
    element.append(this.renderer.domElement, this.overlay);
    this.scene = new THREE.Scene();
    this.scene.add(new THREE.AmbientLight("#ffffff", 1.9));
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
    this.camera.up.set(0, 0, 1);
    const sun = new THREE.DirectionalLight("#ffffff", 1.6);
    sun.position.set(-0.4, -0.5, 1);
    this.camera.add(sun);
    this.scene.add(this.camera);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.zoomToCursor = true;
    this.controls.addEventListener("change", () => this.render());
    this.model = this.result = null;
    this.drawn = new THREE.Group();
    this.scene.add(this.drawn);
    this.texture = new THREE.DataTexture(new Uint8Array(bands.flatMap((c) => [...c, 255])), BANDS, 1);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.texture.needsUpdate = true;
    this._clicks();
    new ResizeObserver(() => this._resize()).observe(element);
    this._resize();
  }

  // --- what is shown
  setModel(model) {
    this.stop();
    this.model = model;
    this.result = null;
    this.selected = null;
    const P = Object.values(model.nodes);
    const low = [0, 1, 2].map((k) => P.reduce((v, p) => Math.min(v, p[k]), Infinity));
    const high = [0, 1, 2].map((k) => P.reduce((v, p) => Math.max(v, p[k]), -Infinity));
    // the graphics card has 7 digits only: draw around the middle of the model
    this.middle = P.length ? low.map((v, k) => (v + high[k]) / 2) : [0, 0, 0];
    this.redraw();
    this.look("3D");
  }

  // kind: "deformed", "diagram", "contour" or null (the model alone); data: the answer of engine.py
  setResult(kind, data, scale = 1) {
    this.stop();
    this.result = kind && { kind, data, scale };
    this.redraw();
  }

  setScale(scale) {
    if (!this.result) return;
    this.result.scale = scale;
    this.redraw();
  }

  setOptions(options) {
    Object.assign(this.options, options);
    this.redraw();
  }

  redraw() {
    for (const child of [...this.drawn.children]) {
      child.geometry.dispose();
      child.material.dispose();
      this.drawn.remove(child);
    }
    this.labels = [];
    this.diagrams = [];
    this.moving = [];
    if (this.model) {
      const kind = this.result?.kind;
      this._drawModel(Boolean(kind));
      if (kind === "deformed") this._drawDeformed();
      if (kind === "diagram") this._drawDiagram();
      if (kind === "contour") this._drawContour();
      this._drawSelection();
    }
    this.render();
  }

  // --- animation of the deformed shape
  play() {
    const start = performance.now();
    const step = (now) => {
      this._phase(Math.sin(((now - start) / 1600) * 2 * Math.PI));
      this.render();
      this.timer = requestAnimationFrame(step);
    };
    this.stop();
    this.timer = requestAnimationFrame(step);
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
  _lines(points, color, width) {
    if (!points.length) return null;
    const each = Array.isArray(color), geometry = new LineSegmentsGeometry().setPositions(points.flatMap((p) => this._in(p)));
    if (each) geometry.setColors(color.flat());
    const material = new LineMaterial({ color: each ? "#ffffff" : color, vertexColors: each, linewidth: width });
    const lines = new LineSegments2(geometry, material);
    lines.frustumCulled = false;
    this.drawn.add(lines);
    return lines;
  }

  _mesh(points, material, index = null, uv = null) {
    if (!points.length) return null;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(points.flatMap((p) => this._in(p)), 3));
    if (index) geometry.setIndex(index);
    if (uv) geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    if (!index) geometry.computeVertexNormals();
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    this.drawn.add(mesh);
    return mesh;
  }

  _dots(points, color, size) {
    if (!points.length) return null;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(points.flatMap((p) => this._in(p)), 3));
    const dots = new THREE.Points(geometry, new THREE.PointsMaterial({ color, size: size * this.renderer.getPixelRatio(), sizeAttenuation: false }));
    dots.frustumCulled = false;
    this.drawn.add(dots);
    return dots;
  }

  _fill(color, opacity) {
    return new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide, transparent: opacity < 1, opacity, depthWrite: opacity === 1,
      polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  }

  _corners(shell) {
    return this.model.shells[shell].nodes.map((n) => this.model.nodes[n]);
  }

  _drawModel(faded) {
    const { nodes, frames, shells, links, supports } = this.model, kind = this.result?.kind;
    const ends = Object.values(frames).map((f) => f.nodes.map((n) => nodes[n]));
    const solid = this.options.extrude && !faded;
    if (solid) this._mesh(this._solids(), new THREE.MeshLambertMaterial({ color: "#8fb0cf", side: THREE.DoubleSide, flatShading: true }));
    this._lines(ends.flat(), faded ? COLOR.shadow : COLOR.frames, solid ? 1 : faded ? 1.5 : 3);
    this._lines(Object.values(links).flatMap((l) => l.map((n) => nodes[n])), faded ? COLOR.shadow : COLOR.links, 2);
    const names = Object.keys(shells), corners = names.flatMap((s) => this._corners(s));
    if (kind !== "contour") {
      if (kind !== "deformed") this._mesh(corners, this._fill(COLOR.areas, faded ? 0.25 : 0.6), this._quads(names.length));
      this._lines(this._edges(corners), faded ? COLOR.shadow : COLOR.areaEdges, 1);
    }
    const many = Object.keys(nodes).length >= 150;
    if (!faded) this._dots(Object.values(nodes), COLOR.points, many ? 4 : 6);
    this._drawSupports(supports);
    const { options } = this;
    if (options.nodes) for (const [n, p] of Object.entries(nodes)) this.labels.push({ p, text: n, color: COLOR.text, dy: -8 });
    if (options.frames) Object.keys(frames).forEach((f, k) => this.labels.push({ p: add(ends[k][0], add(ends[k][1], ends[k][0], -1), 0.5), text: f, color: COLOR.frames, dy: 0 }));
    if (options.shells) for (const s of names) {
      this.labels.push({ p: this._corners(s).reduce((a, p) => add(a, p, 0.25), [0, 0, 0]), text: s, color: "#3c6e99", dy: 0 });
    }
  }

  _quads(n) {
    return Array.from({ length: n }, (_, k) => QUAD.map((i) => 4 * k + i)).flat();
  }

  _edges(corners) {
    return corners.flatMap((p, k) => [p, corners[k % 4 === 3 ? k - 3 : k + 1]]);
  }

  // Triangles of the frames with their sections. An end of a section can have inner corners, so it is divided by three.js.
  _solids() {
    const out = [];
    for (const f of Object.values(this.model.frames)) for (const { points, faces } of f.solids) for (const face of faces) {
      const P = face.map((i) => points[i]);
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
    const s = 0.022 * this.model.size;
    const shapes = {
      fixed: () => [new THREE.BoxGeometry(2.2 * s, 2.2 * s, 0.6 * s), -0.5 * s], roller: () => [new THREE.SphereGeometry(0.6 * s, 16, 12), -0.6 * s],
      pinned: () => [new THREE.ConeGeometry(0.9 * s, 1.5 * s, 16).rotateX(Math.PI / 2), -0.75 * s],
      spring: () => [new THREE.SphereGeometry(0.45 * s, 16, 12), -0.45 * s],
    };
    for (const [kind, shape] of Object.entries(shapes)) {
      const names = Object.keys(supports).filter((n) => supports[n] === kind);
      if (!names.length) continue;
      const [geometry, down] = shape();
      const mesh = new THREE.InstancedMesh(geometry, new THREE.MeshLambertMaterial({ color: kind === "spring" ? COLOR.springs : COLOR.restraints }), names.length);
      names.forEach((n, k) => {
        const [x, y, z] = this._in(this.model.nodes[n]);
        mesh.setMatrixAt(k, new THREE.Matrix4().makeTranslation(x, y, z + down));
      });
      mesh.frustumCulled = false;
      this.drawn.add(mesh);
    }
  }

  // Smallest and largest value, and the place of a value between them from 0 to 1
  _range(values) {
    let low = Infinity, high = -Infinity;
    for (const v of values) {
      low = Math.min(low, v);
      high = Math.max(high, v);
    }
    this.result.range = values.length ? [low, high] : null;
    return (v) => (high > low ? (v - low) / (high - low) : 0.5);
  }

  _banded() {
    return new THREE.MeshBasicMaterial({ map: this.texture, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  }

  _drawDeformed() {
    const { data, scale } = this.result, frames = Object.values(data.frames), shells = Object.keys(this.model.shells);
    const shellNodes = shells.flatMap((s) => this.model.shells[s].nodes);
    const place = this._range([...frames.flatMap((f) => f.values), ...shellNodes.map((n) => data.values[n])]);
    const color = (v) => {
      const c = new THREE.Color().setRGB(...bands[Math.min(BANDS - 1, Math.floor(place(v) * BANDS))].map((x) => x / 255), THREE.SRGBColorSpace);
      return [c.r, c.g, c.b];
    };
    const pairs = (rows) => rows.slice(1).flatMap((r, k) => [rows[k], r]);
    const line = (factor) => frames.flatMap((f) => pairs(f.base.map((p, k) => add(p, f.moved[k], factor))));
    const corner = (factor) => shellNodes.map((n) => add(this.model.nodes[n], data.nodes[n], factor));
    const lines = this._lines(line(scale), frames.flatMap((f) => pairs(f.values.map(color))), 4);
    if (lines) this.moving.push((t) => lines.geometry.setPositions(line(t * scale).flatMap((p) => this._in(p))));
    const mesh = this._mesh(corner(scale), this._banded(), this._quads(shells.length), shellNodes.flatMap((n) => [place(data.values[n]), 0.5]));
    if (!mesh) return;
    const edges = this._lines(this._edges(corner(scale)), "#555555", 1);
    this.moving.push((t) => {
      const P = corner(t * scale);
      mesh.geometry.attributes.position.array.set(P.flatMap((p) => this._in(p)));
      mesh.geometry.attributes.position.needsUpdate = true;
      edges.geometry.setPositions(this._edges(P).flatMap((p) => this._in(p)));
    });
  }

  _drawDiagram() {
    const { data, scale } = this.result, fills = { positive: [], negative: [] }, outline = [], small = 1e-6 * data.largest;
    for (const [name, f] of Object.entries(data.frames)) {
      const shown = new Set();
      const label = (curve, k) => {
        const v = f.values[curve][k], key = v.toFixed(6);
        if (Math.abs(v) <= small || shown.has(key)) return;
        shown.add(key);
        this.labels.push({ p: curves[curve][k], text: short(v), color: COLOR.text, dy: 0, weight: Math.abs(v) });
      };
      const curves = f.values.map((values) => f.base.map((p, k) => add(p, f.direction, scale * values[k])));
      curves.forEach((curve, c) => {
        const values = f.values[c];
        this.diagrams.push({ name, x: f.x, base: f.base, curve });
        for (let k = 0; k + 1 < curve.length; k++) {
          const quad = [f.base[k], f.base[k + 1], curve[k + 1], curve[k]];
          fills[values[k] + values[k + 1] >= 0 ? "positive" : "negative"].push(...quad);
          outline.push(curve[k], curve[k + 1]);
        }
      });
      if (!this.options.values) continue;
      const all = f.values.flatMap((values, c) => values.map((v, k) => [v, c, k])).sort((a, b) => a[0] - b[0]);
      for (const [, c, k] of [all.at(-1), all[0]]) label(c, k);
      for (const k of [0, f.x.length - 1]) f.values.forEach((_, c) => label(c, k));
    }
    for (const [kind, points] of Object.entries(fills)) this._mesh(points, this._fill(COLOR[kind], 0.55), this._quads(points.length / 4));
    this._lines(outline, COLOR.outline, 1.5);
  }

  _drawContour() {
    const { data } = this.result, names = Object.keys(this.model.shells);
    const values = names.flatMap((s) => data.shells[s]), place = this._range(values), corners = names.flatMap((s) => this._corners(s));
    this._mesh(corners, this._banded(), this._quads(names.length), values.flatMap((v) => [place(v), 0.5]));
    this._lines(this._edges(corners), "#666666", 0.7);
  }

  _drawSelection() {
    if (!this.selected) return;
    const { kind, name } = this.selected, { nodes, frames } = this.model;
    if (kind === "node") this._dots([nodes[name]], COLOR.selection, 12);
    if (kind === "frame") this._lines(frames[name].nodes.map((n) => nodes[n]), COLOR.selection, 6);
    if (kind === "shell") this._lines(this._edges(this._corners(name)), COLOR.selection, 4);
  }

  // --- camera
  look(view) {
    const d = new THREE.Vector3(...VIEWS[view]).normalize().multiplyScalar(4 * (this.model?.size ?? 1));
    this.controls.target.set(0, 0, 0);
    this.camera.position.copy(d);
    this.camera.near = 0.01 * (this.model?.size ?? 1);
    this.camera.far = 8 * (this.model?.size ?? 1);
    this.camera.zoom = 1;
    this.controls.update();
    this.fit();
  }

  // The whole model in the window, in the direction it is seen now
  fit() {
    if (!this.model) return;
    this.controls.target.set(0, 0, 0);
    this.camera.position.copy(this.camera.getWorldDirection(new THREE.Vector3()).multiplyScalar(-4 * this.model.size));
    this.camera.updateMatrixWorld();
    const inverse = this.camera.matrixWorld.clone().invert();
    let x = 0, y = 0;
    for (const p of Object.values(this.model.nodes)) {
      const q = new THREE.Vector3(...this._in(p)).applyMatrix4(inverse);
      x = Math.max(x, Math.abs(q.x));
      y = Math.max(y, Math.abs(q.y));
    }
    const room = 0.07 * this.model.size;            // for the diagrams and supports
    this.need = [x + room, y + room];
    this.camera.zoom = 1;
    this._frustum();
    this.controls.update();
    this.render();
  }

  _frustum() {
    const [x, y] = this.need ?? [1, 1], h = Math.max(y, x / this.aspect);
    Object.assign(this.camera, { left: -h * this.aspect, right: h * this.aspect, top: h, bottom: -h });
    this.camera.updateProjectionMatrix();
  }

  _resize() {
    const { clientWidth: w, clientHeight: h } = this.element, ratio = this.renderer.getPixelRatio();
    if (!w || !h) return;
    this.width = w;
    this.height = h;
    this.aspect = w / h;
    this.renderer.setSize(w, h);
    Object.assign(this.overlay, { width: w * ratio, height: h * ratio });
    Object.assign(this.overlay.style, { width: `${w}px`, height: `${h}px` });
    this._frustum();
    this.render();
  }

  // Pixels from the top left corner of the view, and the depth
  screen(p) {
    const v = new THREE.Vector3(...this._in(p)).project(this.camera);
    return [((v.x + 1) / 2) * this.width, ((1 - v.y) / 2) * this.height, v.z];
  }

  render() {
    if (!this.width) return;
    this.renderer.render(this.scene, this.camera);
    const ink = this.overlay.getContext("2d"), ratio = this.renderer.getPixelRatio();
    ink.setTransform(ratio, 0, 0, ratio, 0, 0);
    ink.clearRect(0, 0, this.width, this.height);
    if (!this.model) return;
    ink.font = '11px "Segoe UI", system-ui, sans-serif';
    ink.textAlign = "center";
    ink.textBaseline = "middle";
    ink.lineWidth = 3;
    ink.strokeStyle = "rgba(255,255,255,0.85)";
    // A label that would cover another one is left out, the largest values come first. Zoom in to see the others.
    const taken = new Set();
    if (!this.playing) for (const { p, text, color, dy } of [...this.labels].sort((a, b) => (b.weight ?? 0) - (a.weight ?? 0))) {
      const [x, y] = this.screen(p);
      if (x < 0 || y < 0 || x > this.width || y > this.height) continue;
      const half = ink.measureText(text).width / 2 + 2, cells = [];
      for (let i = Math.floor((x - half) / 8); i <= (x + half) / 8; i++) for (const j of [0, 1]) cells.push(`${i},${Math.floor((y + dy - 6) / 12) + j}`);
      if (cells.some((c) => taken.has(c))) continue;
      cells.forEach((c) => taken.add(c));
      ink.strokeText(text, x, y + dy);
      ink.fillStyle = color;
      ink.fillText(text, x, y + dy);
    }
    this._axes(ink);
  }

  _axes(ink) {
    const inverse = new THREE.Matrix3().setFromMatrix4(this.camera.matrixWorldInverse), x0 = 42, y0 = this.height - 42;
    ink.lineWidth = 2;
    for (const [name, d, color] of [["X", [1, 0, 0], "#C0392B"], ["Y", [0, 1, 0], "#1E8449"], ["Z", [0, 0, 1], "#1F4E9E"]]) {
      const v = new THREE.Vector3(...d).applyMatrix3(inverse);
      if (Math.hypot(v.x, v.y) < 0.05) continue;
      ink.strokeStyle = ink.fillStyle = color;
      ink.beginPath();
      ink.moveTo(x0, y0);
      ink.lineTo(x0 + 26 * v.x, y0 - 26 * v.y);
      ink.stroke();
      ink.fillText(name, x0 + 34 * v.x, y0 - 34 * v.y);
    }
  }

  // --- clicks
  _clicks() {
    const canvas = this.renderer.domElement;
    let down = null;
    canvas.addEventListener("pointerdown", (e) => { down = [e.clientX, e.clientY]; });
    canvas.addEventListener("pointerup", (e) => {
      if (!down || !this.model || e.button !== 0 || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return;
      const box = canvas.getBoundingClientRect();
      this.selected = this.objectAt(e.clientX - box.left, e.clientY - box.top, e.pointerType === "touch" ? 16 : 8);
      this.redraw();
      this.picked(this.selected);
    });
  }

  // {kind, name}, for a frame with the distance x from end i; null if nothing is there
  objectAt(x, y, radius) {
    const { nodes, frames, shells } = this.model, at = [x, y], length = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], (a[2] ?? 0) - (b[2] ?? 0));
    const S = Object.fromEntries(Object.entries(nodes).map(([n, p]) => [n, this.screen(p)]));
    // the nearest place on a segment of the screen: [distance, share of the length]
    const near = (a, b) => {
      const dx = b[0] - a[0], dy = b[1] - a[1], t = Math.min(1, Math.max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / Math.max(dx * dx + dy * dy, 1e-12)));
      return [Math.hypot(a[0] + t * dx - x, a[1] + t * dy - y), t];
    };
    let best = null, limit = radius;
    for (const n in S) {
      const d = Math.hypot(S[n][0] - at[0], S[n][1] - at[1]);
      if (d < limit) [best, limit] = [{ kind: "node", name: n }, d];
    }
    if (best && this.result?.kind !== "diagram") return best;
    limit = radius;
    let frame = null;
    for (const f in frames) {
      const [i, j] = frames[f].nodes, [d, t] = near(S[i], S[j]);
      if (d < limit) [frame, limit] = [{ kind: "frame", name: f, x: t * length(nodes[i], nodes[j]) }, d];
    }
    if (frame) return frame;
    if (best) return best;
    for (const { name, x: stations, base, curve } of this.diagrams) {
      const B = base.map((p) => this.screen(p)), C = curve.map((p) => this.screen(p));
      for (let k = 0; k + 1 < B.length; k++) {
        if (!inside(at, [B[k], B[k + 1], C[k + 1], C[k]])) continue;
        const [a, b] = [near(B[k], C[k])[0], near(B[k + 1], C[k + 1])[0]];
        return { kind: "frame", name, x: stations[k] + (a / Math.max(a + b, 1e-12)) * (stations[k + 1] - stations[k]) };
      }
    }
    let depth = Infinity;
    for (const s in shells) {
      const P = shells[s].nodes.map((n) => S[n]), z = P.reduce((v, p) => v + p[2] / 4, 0);
      if (z < depth && inside(at, P)) [best, depth] = [{ kind: "shell", name: s, node: P.reduce((m, p, k) => (length(p.slice(0, 2), at) < length(P[m].slice(0, 2), at) ? k : m), 0) }, z];
    }
    return best;
  }
}

function inside([x, y], polygon) {
  let odd = false;
  polygon.forEach(([x1, y1], k) => {
    const [x2, y2] = polygon[(k + 1) % polygon.length];
    if (y1 > y !== y2 > y && x1 + ((y - y1) * (x2 - x1)) / (y2 - y1) > x) odd = !odd;
  });
  return odd;
}
