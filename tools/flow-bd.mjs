// Chạy công cụ Flow riêng cho kênh Bo (Chrome cổng 9334, profile riêng): node scripts/bd.mjs <tool> '<json args>'
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
const [tool, argsJson] = process.argv.slice(2);
const env = { ...process.env, FLOW_MCP_HOME: process.env.FLOW_BD_HOME || (process.env.USERPROFILE || process.env.HOME) + "/.flow-mcp-bongda", FLOW_MCP_CDP_PORT: "9334", FLOW_MCP_PORT: "8788", FLOW_MCP_OUTPUT: process.env.FLOW_BD_OUT || (process.env.USERPROFILE || process.env.HOME) + "/flow-mcp-out-bongda" };
const client = new Client({ name: "bd", version: "0" });
await client.connect(new StdioClientTransport({ command: "node", args: ["dist/index.js"], env }));
const r = await client.callTool({ name: tool, arguments: argsJson ? JSON.parse(argsJson) : {} }, undefined, { timeout: 900_000 });
let t = r.content[0].text; try { const j = JSON.parse(t); if (tool === "flow_status") { delete j.playbook; } t = JSON.stringify(j, null, 1); } catch {}
console.log(t.slice(0, 3000));
await client.close(); process.exit(0);
