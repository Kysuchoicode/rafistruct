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
