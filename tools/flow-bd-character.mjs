import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
const env = { ...process.env, FLOW_MCP_HOME: process.env.FLOW_BD_HOME || (process.env.USERPROFILE || process.env.HOME) + "/.flow-mcp-bongda", FLOW_MCP_CDP_PORT: "9334", FLOW_MCP_PORT: "8788", FLOW_MCP_OUTPUT: process.env.FLOW_BD_OUT || (process.env.USERPROFILE || process.env.HOME) + "/flow-mcp-out-bongda" };
const client = new Client({ name: "bd", version: "0" });
await client.connect(new StdioClientTransport({ command: "node", args: ["dist/index.js"], env }));
const call = async (name, args) => { const r = await client.callTool({ name, arguments: args }, undefined, { timeout: 900_000 }); return r.content[0].text; };
let t = await call("flow_character", { name: "Bo", image: "ep01_ronaldo/art/raw/bo_vui_chao.jpg" });
console.log(t.slice(0, 800));
try { const j = JSON.parse(t); if (j.task_id) { for (let i = 0; i < 12; i++) { const w = await call("flow_wait", { job_ids: [j.task_id] }); console.log(w.slice(0, 800)); if (w.includes("\"finished\": true")) break; } } } catch (e) { console.log(e.message); }
console.log((await call("flow_characters", {})).slice(0, 600));
await client.close(); process.exit(0);
