// The Web Worker: Python runs here, so that the page answers while an analysis runs.
// In: {id, call, args}, a function of engine.py. Out: {id, value} or {id, error}; before that {progress} and {ready} or {failed}.
import { start } from "./runtime.js";

const engine = start((progress) => postMessage({ progress })).then((python) => python.pyimport("engine"));
engine.then((e) => postMessage({ ready: JSON.parse(e.version()) }), (error) => postMessage({ failed: reason(error) }));

// The last line of a Python traceback: "ValueError: ..."
function reason(error) {
  return String(error?.message ?? error).trim().split("\n").pop();
}

onmessage = async ({ data: { id, call, args } }) => {
  try {
    const e = await engine;
    postMessage({ id, value: JSON.parse(e[call](...args)) });
  } catch (error) {
    postMessage({ id, error: reason(error) });
  }
};
