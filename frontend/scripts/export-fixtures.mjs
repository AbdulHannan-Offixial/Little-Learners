/**
 * Compiles gallery fixtures with the installed TypeScript, then writes fixtures.json.
 * Uses the OS temp directory so nothing lands in the production Vite bundle.
 */
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";

const __dirname = dirname(fileURLToPath(import.meta.url));
const frontendRoot = join(__dirname, "..");
const outJson = join(frontendRoot, "src", "gallery", "fixtures.json");
const require = createRequire(import.meta.url);

function fail(msg) {
  console.error("export:fixtures failed:", msg);
  process.exit(1);
}

const tmp = mkdtempSync(join(tmpdir(), "ll-fixtures-"));
const tsconfigPath = join(tmp, "tsconfig.export.json");

const tsconfig = {
  compilerOptions: {
    outDir: join(tmp, "out"),
    rootDir: join(frontendRoot, "src"),
    module: "ES2022",
    moduleResolution: "Bundler",
    target: "ES2022",
    skipLibCheck: true,
    esModuleInterop: true,
    strict: true,
    declaration: false,
    sourceMap: false,
  },
  include: [
    join(frontendRoot, "src", "gallery", "fixtures.ts").replace(/\\/g, "/"),
    join(frontendRoot, "src", "gallery", "invalidFixtures.ts").replace(/\\/g, "/"),
    join(frontendRoot, "src", "types.ts").replace(/\\/g, "/"),
    join(frontendRoot, "src", "typesV2.ts").replace(/\\/g, "/"),
  ],
};

try {
  writeFileSync(tsconfigPath, JSON.stringify(tsconfig, null, 2));

  const tscJs = require.resolve("typescript/lib/tsc.js");
  execFileSync(process.execPath, [tscJs, "-p", tsconfigPath], {
    cwd: frontendRoot,
    stdio: ["ignore", "pipe", "pipe"],
  });

  const galleryUrl = pathToFileURL(join(tmp, "out", "gallery", "fixtures.js")).href;
  const invalidUrl = pathToFileURL(join(tmp, "out", "gallery", "invalidFixtures.js")).href;
  const { GALLERY } = await import(galleryUrl);
  const { INVALID_FIXTURES } = await import(invalidUrl);

  if (!Array.isArray(GALLERY) || !Array.isArray(INVALID_FIXTURES)) {
    fail("compiled modules did not export GALLERY / INVALID_FIXTURES arrays");
  }

  const entries = [];
  for (const g of GALLERY) {
    const expect = g.expect ?? "valid";
    const row = {
      id: g.id,
      type: g.block?.type ?? g.type,
      label: g.label,
      expect,
      block: g.block,
    };
    if (expect === "invalid" && g.reason) row.reason = g.reason;
    entries.push(row);
  }
  for (const g of INVALID_FIXTURES) {
    const row = {
      id: g.id,
      type: g.block?.type ?? g.type,
      label: g.label,
      expect: "invalid",
      reason: g.reason,
      block: g.block,
    };
    entries.push(row);
  }

  const json = JSON.stringify(entries, null, 2) + "\n";
  writeFileSync(outJson, json, "utf8");

  // Sanity: re-parse
  JSON.parse(readFileSync(outJson, "utf8"));
  console.log(`Wrote ${entries.length} fixtures to ${outJson}`);
} catch (e) {
  fail(e instanceof Error ? e.message + (e.stderr ? "\n" + e.stderr.toString() : "") : String(e));
} finally {
  try {
    rmSync(tmp, { recursive: true, force: true });
  } catch {
    /* ignore cleanup errors */
  }
}
