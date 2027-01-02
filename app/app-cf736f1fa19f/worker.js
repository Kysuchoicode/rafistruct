// The Web Worker: Python runs here, so that the page answers while an analysis runs.
// In: {id, call, args, needs}, a function of engine.py and the libraries for documents that it needs (see runtime.js). Out: {id, value} or {id, error};
// before that {progress} and {ready} or {failed}.
import { more, start } from "./runtime.js";

const program = start((progress) => postMessage({ progress })), engine = program.then((python) => python.pyimport("engine"));
engine.then((e) => postMessage({ ready: JSON.parse(e.version()) }), (error) => postMessage({ failed: reason(error) }));

// The last line of a Python traceback: "ValueError: ..."
function reason(error) {
  return String(error?.message ?? error).trim().split("\n").pop();
}

onmessage = async ({ data: { id, call, args, needs } }) => {
  try {
    const e = await engine;
    if (needs) await more(await program, needs);
    const answer = e[call](...args);
    if (typeof answer === "string") return postMessage({ id, value: JSON.parse(answer) });
    const value = answer.toJs();            // a file
    answer.destroy();
    postMessage({ id, value }, [value.buffer]);
  } catch (error) {
    postMessage({ id, error: reason(error) });
  }
  return undefined;
};
