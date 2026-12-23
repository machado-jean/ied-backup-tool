// PostToolUse hook for Edit and Write (.claude/settings.json).
//
// Poka-yoke step of the PDCA workflow: runs Ruff only on the Python file that
// was just edited, so a lint problem shows up right away instead of in the
// Check step. On failure it exits with code 2, which shows the output on stderr
// to Claude; the edit itself is kept. Files outside src/, tests/ and scripts/,
// non-Python files, missing files and a missing .venv or Ruff are ignored (exit 0).
import { existsSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import path from "node:path";

const MAX_LINES = 40;
const PYTHON = [".venv/Scripts/python.exe", ".venv/bin/python"];

export function lintTarget(filePath, projectDir) {
  if (typeof filePath !== "string" || filePath === "") return null;
  const relative = path.relative(projectDir, path.resolve(projectDir, filePath));
  if (relative.startsWith("..") || path.isAbsolute(relative)) return null;
  const normalized = relative.split(path.sep).join("/");
  return /^(src|tests|scripts)\/.+\.py$/.test(normalized) ? normalized : null;
}

function main() {
  let payload;
  try {
    payload = JSON.parse(readFileSync(0, "utf8"));
  } catch {
    process.exit(0);
  }
  const projectDir = process.env.CLAUDE_PROJECT_DIR || process.cwd();
  const target = lintTarget(payload?.tool_input?.file_path, projectDir);
  const python = PYTHON.map((name) => path.join(projectDir, name)).find(existsSync);
  if (target === null || !python || !existsSync(path.join(projectDir, target))) process.exit(0);

  const result = spawnSync(python, ["-m", "ruff", "check", "--output-format=concise", target], {
    cwd: projectDir,
    encoding: "utf8",
  });
  if (result.error || result.status === null || result.status === 0) process.exit(0);

  if (/No module named ruff/.test(result.stderr ?? "")) process.exit(0);

  const output = `${result.stdout ?? ""}${result.stderr ?? ""}`.trim().split(/\r?\n/);
  const shown = output.slice(0, MAX_LINES).join("\n");
  const more = output.length > MAX_LINES ? `\n(+${output.length - MAX_LINES} linhas)` : "";
  process.stderr.write(`Ruff encontrou problemas em ${target}; corrija antes de seguir:\n${shown}${more}\n`);
  process.exit(2);
}

if (process.argv[1]?.endsWith("lint-edited.mjs")) {
  main();
}
