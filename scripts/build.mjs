// Builds src/ into dist/ with tsc, or (--check) builds into a scratch
// directory and fails if the committed dist/ differs. dist/ is committed
// so a git install needs no build step and no devDependencies. A build also
// copies the CUE library into the Python package (python/src/motif/library),
// which pytest checks against cue/.
import { execFileSync } from "node:child_process";
import { cpSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const check = process.argv.includes("--check");
const out = check ? mkdtempSync(join(tmpdir(), "motif-")) : "dist";
if (!check) rmSync(out, { recursive: true, force: true });
execFileSync("npx", ["tsc", "-p", "tsconfig.build.json", "--outDir", out], { stdio: "inherit" });
cpSync("src/styles.css", join(out, "styles.css"));
if (!check) for (const pkg of ["document", "requirements", "presentation"]) {
  rmSync(join("python/src/motif/library", pkg), { recursive: true, force: true });
  cpSync(join("cue", pkg), join("python/src/motif/library", pkg), { recursive: true });
}

if (check) {
  const files = dir => readdirSync(dir).flatMap(name =>
    statSync(join(dir, name)).isDirectory() ? files(join(dir, name)).map(f => join(name, f)) : [name]);
  const built = files(out).sort(), committed = files("dist").sort();
  const stale = [...new Set([...built, ...committed])].filter(name =>
    !built.includes(name) || !committed.includes(name) ||
    readFileSync(join(out, name), "utf8") !== readFileSync(join("dist", name), "utf8"));
  rmSync(out, { recursive: true, force: true });
  if (stale.length) {
    console.error(`dist/ is stale; run npm run build and commit:\n  ${stale.join("\n  ")}`);
    process.exit(1);
  }
}
