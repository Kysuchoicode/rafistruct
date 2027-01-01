// Test of the built web version in a real browser (ROADMAP 17.1), after `python web/build.py`:
//     node web/check.mjs [--models F001,S001] [--site dist/web]
// 1. The page opens a model whose weight is known by hand, runs it and shows the reaction; a wrong file and an unstable model give a message.
// 2. The models of verification/ agree with the stored results of OpenSees, with the limits of tests/test_vs_opensees.py.
// The browser is Chrome, or the program that the variable CHROME names.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { availableParallelism } from "node:os";
import { extname, join, normalize, resolve } from "node:path";
import { chromium } from "playwright-core";

const root = resolve(import.meta.dirname, "..");
const option = (name, value) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : value);
const site = resolve(option("--site", join(root, "dist", "web")));
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm", ".json": "application/json" };

const python = (code) => execFileSync(process.env.PYTHON ?? "python", ["-c", code], { cwd: root, maxBuffer: 1e9, env: { ...process.env, PYTHONPATH: join(root, "src") } });
const verification = python(`
import io, pathlib, sys, zipfile
out = io.BytesIO()
with zipfile.ZipFile(out, "w") as z:
    for f in sorted(pathlib.Path("verification").rglob("*")):
        if f.suffix in (".py", ".gz", ".json"):
            z.write(f, f.relative_to("verification"))
sys.stdout.buffer.write(out.getvalue())`);

const server = createServer((request, response) => {
  const path = normalize(decodeURIComponent(new URL(request.url, "http://x").pathname)).replaceAll("\\", "/");
  try {
    const body = path === "/verification.zip" ? verification
      : path === "/check.py" ? readFileSync(join(import.meta.dirname, "check.py"))
        : readFileSync(join(site, path.endsWith("/") ? `${path}index.html` : path));
    response.writeHead(200, { "Content-Type": TYPES[extname(path) || ".html"] ?? "application/octet-stream" }).end(body);
  } catch {
    response.writeHead(404).end();
  }
}).listen(0, "127.0.0.1");
await new Promise((done) => server.once("listening", done));
const address = `http://127.0.0.1:${server.address().port}/`;
const browser = () => chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : { channel: "chrome" });

function expect(ok, text) {
  if (!ok) throw new Error(text);
}

// Frame of tests/test_gui_smoke.py. Volumes: columns 4 x 0.4 x 0.4 x 3.6 = 2.304 m3, beams 2 x (6 + 5) x 0.3 x 0.6 = 3.96 m3,
// slab 6 x 5 x 0.15 = 4.5 m3, together 10.764 m3 of 25 kN/m3 = 269.1 kN.
async function checkPage() {
  const file = (supports) => ({
    name: "model.scm", mimeType: "application/json", buffer: python(`
import json
from rafistruct.gui import templates
doc = templates.frame_3d(1, 6.0, 1, 5.0, 1, 3.6, True, 2)
if not ${supports ? "True" : "False"}:
    for n in doc.model.nodes.values():
        n.restraint = (False,) * 6
print(json.dumps(doc.file_data()))`),
  });
  const b = await browser();
  const page = await b.newPage();
  const outside = [], errors = [];
  page.on("request", (r) => { if (/^https?:/.test(r.url()) && !r.url().startsWith(address)) outside.push(r.url()); });
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(address);
  const status = (text) => page.waitForFunction((t) => document.getElementById("status").textContent.includes(t), text, { timeout: 120000 })
    .catch(async () => { throw new Error(`the page says "${await page.textContent("#status")}", not "${text}"`); });
  await status("Ready");
  expect(await page.isDisabled("#run"), "Run Analysis can be pressed without a model");

  await page.setInputFiles("#file", file(true));
  await status("is open");
  await page.click("#run");
  await status("Analysis finished");
  const rows = await page.$$eval("#reactions tr", (all) => all.map((r) => [...r.cells].map((c) => c.textContent)));
  const [header, dead] = [rows[0], rows.find((r) => r[0] === "DEAD")];
  expect(dead[header.indexOf("Total FZ")] === "269.1000", `reaction of DEAD: ${dead}`);

  await page.setInputFiles("#file", { name: "wrong.scm", mimeType: "text/plain", buffer: Buffer.from("no model") });
  await status("JSONDecodeError");
  await page.setInputFiles("#file", file(false));
  await status("is open");
  await page.click("#run");
  await status("Analysis failed");
  expect((await page.$$("#reactions tr")).length === 0, "results of a failed analysis");

  for (const value of (await page.$$eval("#sample option", (all) => all.map((o) => o.value))).filter(Boolean)) {
    await page.selectOption("#sample", value);
    await status("is open");
    await page.click("#run");
    await status("Analysis finished");
    const error = Number((await page.textContent("#status")).match(/load: (.+)\.$/)[1]);
    expect(error <= 1e-9, `${value}: reaction and load differ by ${error}`);
    console.log(`sample ${value}: ${await page.textContent("#status")}`);
  }
  expect(!outside.length, `the page asked other servers: ${outside}`);
  expect(!errors.length, errors.join("\n"));
  await b.close();
  console.log("page: passed");
}

async function checkModels() {
  const all = Object.keys(JSON.parse(readFileSync(join(root, "verification/reference/opensees/levels.json"), "utf8")));
  const chosen = option("--models")?.split(",");
  const names = all.filter((n) => !chosen || chosen.includes(n));
  expect(names.length === (chosen ?? all).length, "unknown model");
  const total = names.length, wrong = [];
  let worst = 0;
  // one browser for each processor, each takes the next model
  await Promise.all(Array.from({ length: Math.min(availableParallelism(), 4, total) }, async () => {
    const b = await browser();
    const page = await b.newPage();
    await page.goto(`${address}LICENSE`);
    await page.evaluate(async (base) => {
      const { start } = await import(`${base}runtime.js`);
      window.python = await start();
      window.python.unpackArchive(await (await fetch(`${base}verification.zip`)).arrayBuffer(), "zip", { extractDir: "/verification" });
      window.python.runPython(await (await fetch(`${base}check.py`)).text());
    }, address);
    for (let name = names.shift(); name; name = names.shift()) {
      const text = await page.evaluate((n) => window.python.globals.get("compare")(n), name);
      if (text) wrong.push(text);
    }
    worst = Math.max(worst, await page.evaluate(() => window.python.runPython("Checked.worst")));
    await b.close();
  }));
  expect(!wrong.length, `${wrong.length} of ${total} models differ from OpenSees:\n${wrong.join("\n")}`);
  console.log(`${total} models agree with OpenSees; largest difference of reaction and load ${worst.toExponential(1)}`);
}

try {
  await checkPage();
  await checkModels();
} catch (error) {
  console.error(error);
  process.exitCode = 1;
}
server.close();
process.exit();
