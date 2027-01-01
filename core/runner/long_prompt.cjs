// Restore the normal ZCode argv before its entry point parses options.
if (process.argv[2] === "--nma-prompt-file") {
  process.argv[3] = require("node:fs").readFileSync(process.argv[3], "utf8");
  process.argv[2] = "--prompt";
}
