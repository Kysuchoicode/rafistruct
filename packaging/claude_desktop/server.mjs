// Extension of Claude Desktop: passes the tool calls of Claude to the running program and its answers back.
// It has no access to files or the network. description.json is written by build.py from rafistruct.assistant.channel.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { connect } from "node:net";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { McpServer, fromJsonSchema } from "@modelcontextprotocol/server";
import { serveStdio } from "@modelcontextprotocol/server/stdio";

const { app, version, channel_prefix, instructions, tools } =
  JSON.parse(readFileSync(new URL("./description.json", import.meta.url), "utf8"));
const TIMEOUT = 120_000; // ms

// the same name as channel_name() in rafistruct.assistant.channel
const name = channel_prefix + createHash("sha256").update(homedir(), "utf8").digest("hex").slice(0, 16);
const path = process.platform === "win32" ? `\\\\.\\pipe\\${name}` : join(tmpdir(), name);

function ask(tool, args) {
  return new Promise((resolve, reject) => {
    const parts = [];
    const socket = connect(path, () => socket.write(JSON.stringify({ tool, arguments: args ?? {} }) + "\n"));
    socket.setTimeout(TIMEOUT, () => socket.destroy(new Error(`${app} did not answer in ${TIMEOUT / 1000} s`)));
    socket.on("data", (data) => {
      parts.push(data);
      if (data.includes(10)) {
        socket.destroy();
        try {
          resolve(JSON.parse(Buffer.concat(parts).toString("utf8")));
        } catch (error) {
          reject(error);
        }
      }
    });
    socket.on("error", (error) => reject(["ENOENT", "ECONNREFUSED"].includes(error.code)
      ? new Error(`${app} is not running, or its connection is off. Ask the user to open ${app} and switch on ` +
                  "Options > Connect to Claude Desktop.")
      : error));
    socket.on("close", () => reject(new Error(`${app} closed the connection without an answer`)));
  });
}

serveStdio(() => {
  const server = new McpServer({ name: app, version }, { instructions });
  for (const { name: tool, description, input_schema, read_only } of tools) {
    server.registerTool(tool, {
      description,
      inputSchema: fromJsonSchema(input_schema),
      annotations: { readOnlyHint: read_only, destructiveHint: false, idempotentHint: read_only, openWorldHint: false },
    }, async (args) => {
      try {
        const { result, error } = await ask(tool, args);
        if (result === undefined) throw new Error(error ?? `${app} gave no answer`);
        return { content: [{ type: "text", text: JSON.stringify(result) }] };
      } catch (error) {
        return { isError: true, content: [{ type: "text", text: error.message }] };
      }
    });
  }
  return server;
});
