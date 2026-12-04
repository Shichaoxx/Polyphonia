import { build } from "esbuild";
import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const web = new URL("../src/polyphonia/web/", import.meta.url);
const [template, css, consoleJs, bundle] = await Promise.all([
  readFile(new URL("index.html", web), "utf8"),
  readFile(new URL("assets/styles.css", web), "utf8"),
  readFile(new URL("assets/app.js", web), "utf8"),
  build({
    entryPoints: [fileURLToPath(new URL("src/bridge.mjs", import.meta.url))],
    bundle: true, minify: true, format: "iife", write: false,
  }),
]);
const scripts = ["window.__POLYPHONIA_MCP_APP__ = true;", bundle.outputFiles[0].text, consoleJs]
  .map(js => `<script>${js.replace(/<\/script/gi, "<\\/script")}</script>`).join("\n");
const html = template
  .replace('<link rel="stylesheet" href="/assets/styles.css">', () => `<style>${css}</style>`)
  .replace('<script src="/assets/app.js" defer></script>', () => scripts);
if (/<link\b|<script\b[^>]*\bsrc=/i.test(html) || Buffer.byteLength(html) >= 1024 * 1024) {
  throw new Error("Expected a self-contained MCP App smaller than 1 MiB");
}
await writeFile(new URL("mcp_app.html", web), html);
