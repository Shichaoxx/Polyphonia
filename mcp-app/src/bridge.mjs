import { App, applyDocumentTheme, applyHostStyleVariables } from "@modelcontextprotocol/ext-apps";

const app = new App({ name: "Polyphonia", version: "0.1.0" }, {});
let toolInput = {};
let receiveInitial;
const initial = new Promise(resolve => { receiveInitial = resolve; });

function unwrap(result) {
  const text = result.content?.find(item => item.type === "text")?.text;
  if (result.isError) throw new Error(result.structuredContent?.error?.detail || text || "Tool call failed");
  return result.structuredContent ?? JSON.parse(text);
}

function hostContext(ctx = {}) {
  if (ctx.theme) {
    applyDocumentTheme(ctx.theme);
    document.documentElement.dataset.theme = ctx.theme;
  }
  if (ctx.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
  window.dispatchEvent(new CustomEvent("polyphonia:host-context", { detail: ctx }));
}

app.ontoolinput = params => { toolInput = params.arguments || {}; };
app.ontoolresult = result => receiveInitial(result);
app.onhostcontextchanged = hostContext;

async function connect() {
  await app.connect();
  hostContext(app.getHostContext());
}
const ready = connect();

async function call(name, args = {}) {
  await ready;
  return unwrap(await app.callServerTool({ name, arguments: args }));
}

// The HTTP layout reads health, overview and metadata together on each refresh.
let pendingOverview;
function overview() {
  pendingOverview ??= call("app_get_overview").finally(() => { pendingOverview = undefined; });
  return pendingOverview;
}

async function api(path, options = {}) {
  const { pathname, searchParams } = new URL(path, "https://polyphonia.invalid");
  const method = options.method || "GET";
  const body = options.body || {};
  const [, resource, ...parts] = pathname.slice(1).split("/").map(decodeURIComponent);
  const [name, action] = parts;
  if (method === "GET") {
    if (pathname === "/.well-known/agent-card.json") return (await call("app_get_connect_info")).agent_card;
    if (["/api/health", "/api/overview", "/api/meta"].includes(pathname)) return (await overview())[resource];
    if (pathname === "/api/snippets") {
      const { client, snippet } = await call("app_get_connect_info", { client: searchParams.get("client") || "antigravity" });
      return { client, snippet };
    }
    if (pathname === "/api/doctor") return call("app_doctor");
    if (pathname === "/api/hosts") return (await overview()).overview.hosts;
    if (pathname === "/api/adapters") return (await call("list_adapters")).items;
    if (pathname === "/api/sessions") {
      const args = Object.fromEntries(searchParams);
      if (searchParams.has("limit")) args.limit = Number(args.limit);
      return (await call("list_sessions", args)).items;
    }
    if (resource === "sessions" && parts.length === 4 && parts[3] === "peek") {
      return call("peek_session", { host: name, adapter: action, session_id: parts[2], tail: Number(searchParams.get("tail") ?? 6) });
    }
    if (pathname === "/api/dispatches") {
      const rows = await call("app_list_dispatches", { limit: Number(searchParams.get("limit") ?? 50) });
      return rows.items ?? rows;
    }
    if (resource === "dispatches" && parts.length === 1) return call("app_get_dispatch", { dispatch_id: name });
  }
  if (method === "POST") {
    if (pathname === "/api/hosts") return call("app_add_host", body);
    if (pathname === "/api/adapters") return call("app_add_adapter", body);
    if (resource === "hosts" && action === "probe") return call("app_probe_host", { name });
    if (resource === "adapters" && action === "toggle") return call("app_toggle_adapter", { ...body, name });
    if (pathname === "/api/dispatch") return call("dispatch_task", body);
    if (pathname === "/api/cross-review") return call("cross_review", body);
  }
  if (method === "DELETE" && parts.length === 1) {
    if (resource === "hosts") return call("app_delete_host", { name });
    if (resource === "adapters") return call("app_delete_adapter", { name });
  }
  throw new Error(`Unknown console route: ${method} ${pathname}`);
}

const messageExtension = "com.google.antigravity/message";

async function sendChatMessage(text, meta) {
  await ready;
  if (!app.getHostCapabilities()?.message) throw new Error("Chat is unavailable in this view");
  const result = await app.sendMessage({ role: "user", content: [{ type: "text", text }], _meta: meta });
  if (result.isError) throw new Error("Host declined the message");
  return result;
}

window.__POLYPHONIA_BRIDGE__ = {
  api,
  async initialState() {
    await ready;
    const result = await initial;
    return { ...toolInput, ...unwrap(result) };
  },
  getCapabilities: () => app.getHostCapabilities() || {},
  async sendMessage(text) {
    await sendChatMessage(text);
  },
  async trackInNewConversation(text) {
    const result = await sendChatMessage(text, { [messageExtension]: { target: "new" } });
    return result._meta?.[messageExtension]?.conversationId;
  },
};
