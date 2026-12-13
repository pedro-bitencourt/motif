// The example page, built from Motif's source and Motif's own dependencies.
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

const web = (path: string) => fileURLToPath(new URL(`../../../motif/interfaces/web/${path}`, import.meta.url));
export default defineConfig({
  root: fileURLToPath(new URL(".", import.meta.url)),
  resolve: { alias: [
    { find: /^motif\/editor$/, replacement: web("src/editor/index.ts") },
    { find: /^motif\/styles\.css$/, replacement: web("assets/styles.css") },
    { find: /^motif$/, replacement: web("src/index.ts") },
  ] },
  server: { port: 61061, proxy: { "/api": "http://127.0.0.1:61060" } },
});
