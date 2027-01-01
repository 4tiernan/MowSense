// Builds the committed panel bundle. Output must be identical on every platform,
// because CI compares it with the files in custom_components/mowsense/frontend/.
import { build } from "esbuild";
import { fileURLToPath } from "node:url";

const here = fileURLToPath(new URL(".", import.meta.url));

await build({
  absWorkingDir: here,
  entryPoints: ["src/mowsense-panel.ts"],
  outfile: "../custom_components/mowsense/frontend/mowsense-panel.js",
  bundle: true,
  format: "esm",
  target: "es2022",
  minify: true,
  charset: "ascii",
  legalComments: "eof",
  logLevel: "info",
});
