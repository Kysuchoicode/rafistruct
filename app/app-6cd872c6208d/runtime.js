// Starts Python with RafiStruct in the browser (ROADMAP 17). Everything comes from the folder of the page, nothing from another server.
import { loadPyodide } from "../python-640136233fc4/pyodide.mjs";

const here = new URL("./", import.meta.url);

export async function start(progress = () => {}) {
  progress("Loading Python");
  const python = await loadPyodide({ indexURL: new URL("../python-640136233fc4/", here).href });
  progress("Loading the numerical libraries");
  // A library that does not load is only a line in the log of Pyodide, so ask what is there
  const wanted = ["numpy", "scipy"];
  await python.loadPackage(wanted, { messageCallback: () => {} });
  const missing = wanted.filter((name) => !(name in python.loadedPackages));
  if (missing.length) throw new Error(`could not load ${missing.join(", ")}`);
  progress("Loading RafiStruct");
  const answer = await fetch(new URL("rafistruct.zip", here));
  if (!answer.ok) throw new Error(`rafistruct.zip: ${answer.status} ${answer.statusText}`);
  python.unpackArchive(await answer.arrayBuffer(), "zip", { extractDir: "/rafistruct" });
  python.runPython('import sys; sys.path.insert(0, "/rafistruct")');
  return python;
}

// What only a document needs is loaded when the first one is made: "xlsx", "docx" or "pdf", see DOCUMENTS in build.py
const there = new Set();

export async function more(python, kind) {
  const folder = new URL("../documents-9cb8dba0aca9/", here), list = await (await fetch(new URL("files.json", folder))).json();
  for (const name of list[kind].filter((n) => !there.has(n))) {
    const url = new URL(name, folder).href;
    if (name.endsWith(".whl")) {
      await python.loadPackage(url, { messageCallback: () => {} });
      if (!Object.values(python.loadedPackages).includes(url)) throw new Error(`could not load ${name}`);
    } else {
      const answer = await fetch(url);
      if (!answer.ok) throw new Error(`${name}: ${answer.status} ${answer.statusText}`);
      python.FS.mkdirTree("/fonts");
      python.FS.writeFile(`/fonts/${name}`, new Uint8Array(await answer.arrayBuffer()));
    }
    there.add(name);
  }
}
