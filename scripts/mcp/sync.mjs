#!/usr/bin/env node
// Generates MCP configs for every agent from one source, mcp/servers.json.
//   node scripts/mcp/sync.mjs                  regenerate the configs
//   node scripts/mcp/sync.mjs --enable NAME    enable a server for all agents, then regenerate
//   node scripts/mcp/sync.mjs --disable NAME   disable a server for all agents, then regenerate
// Writes:
//   .mcp.json                (Claude Code)
//   .cursor/mcp.json         (Cursor)
//   opencode.json            (opencode; only its "mcp" key is replaced)
// Servers with "requires" start through scripts/mcp/with-env.sh, which loads .env, so no secret ever lands in these files.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const srcPath = join(root, "mcp", "servers.json");
const src = JSON.parse(readFileSync(srcPath, "utf8"));

const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  const flag = argv[i];
  if (flag !== "--enable" && flag !== "--disable") {
    console.error(`unknown argument: ${flag}`);
    process.exit(1);
  }
  const name = argv[++i];
  if (!src.servers[name]) {
    console.error(`unknown server "${name}". Known: ${Object.keys(src.servers).join(", ")}`);
    process.exit(1);
  }
  src.servers[name].enabled = flag === "--enable";
  writeFileSync(srcPath, JSON.stringify(src, null, 2) + "\n");
}

// Resolves the repo or worktree root when the server starts, so it works from any subdirectory and any worktree.
const ENV_LAUNCHER = 'exec "$(git rev-parse --show-toplevel)/scripts/mcp/with-env.sh" "$@"';
const requireFlags = (s) => (s.requires ?? []).map((v) => `--require=${v}`);
const launch = (name, s) =>
  s.requires?.length
    ? { command: "bash", args: ["-c", ENV_LAUNCHER, `mcp-${name}`, ...requireFlags(s), ...s.command] }
    : { command: s.command[0], args: s.command.slice(1) };

const claude = { mcpServers: {} };
const cursor = { mcpServers: {} };
const opencodeMcp = {};

for (const [name, s] of Object.entries(src.servers)) {
  if (s.url) {
    if (s.enabled) {
      claude.mcpServers[name] = { type: "http", url: s.url };
      cursor.mcpServers[name] = { url: s.url };
    }
    opencodeMcp[name] = { type: "remote", url: s.url, enabled: Boolean(s.enabled) };
    continue;
  }
  const l = launch(name, s);
  if (s.enabled) {
    claude.mcpServers[name] = { type: "stdio", ...l };
    // Cursor may start servers outside the repo dir, so it gets ${workspaceFolder} instead of git rev-parse.
    cursor.mcpServers[name] = s.requires?.length
      ? { command: "bash", args: ["${workspaceFolder}/scripts/mcp/with-env.sh", ...requireFlags(s), ...s.command] }
      : l;
  }
  opencodeMcp[name] = { type: "local", command: [l.command, ...l.args], enabled: Boolean(s.enabled) };
}

const write = (rel, obj) => {
  const p = join(root, rel);
  mkdirSync(dirname(p), { recursive: true });
  writeFileSync(p, JSON.stringify(obj, null, 2) + "\n");
  console.log(`wrote ${rel}`);
};
write(".mcp.json", claude);
write(".cursor/mcp.json", cursor);

const ocPath = join(root, "opencode.json");
const oc = existsSync(ocPath) ? JSON.parse(readFileSync(ocPath, "utf8")) : { $schema: "https://opencode.ai/config.json" };
oc.mcp = opencodeMcp;
write("opencode.json", oc);

const on = Object.entries(src.servers).filter(([, s]) => s.enabled).map(([n]) => n);
const off = Object.entries(src.servers).filter(([, s]) => !s.enabled).map(([n]) => n);
console.log(`enabled: ${on.join(", ") || "(none)"}  |  available: ${off.join(", ") || "(none)"}`);
