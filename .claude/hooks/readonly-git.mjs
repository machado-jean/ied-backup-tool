// PreToolUse hook of the revisor-codigo subagent (.claude/agents/revisor-codigo.md).
//
// Reads the hook JSON from stdin and allows only read-only Git inspection:
// `git diff`, `git status`, `git log` and `git show`, as a single command.
// Anything else exits with code 2, which blocks the tool call and shows the
// message on stderr to Claude. Covers both the Bash and the PowerShell tools,
// which share the `tool_input.command` field.
import { readFileSync } from "node:fs";

const ALLOWED = /^git\s+(?:--no-pager\s+)?(?:diff|status|log|show)(?:\s|$)/;
// Shell operators, redirection, substitution, grouping, quotes and line breaks
// could chain or smuggle another command (PowerShell runs what is inside plain
// parentheses); options that write files or run external programs
// turn an inspection into a side effect.
const FORBIDDEN = [
  /[;&|<>`\r\n(){}$@'"\\]/,
  /(?:^|\s)--output(?!-indicator)/,
  /(?:^|\s)--ext-diff(?:\s|$)/,
  /(?:^|\s)--textconv(?:\s|$)/,
  /(?:^|\s)-c\s/,
  /(?:^|\s)--exec-path/,
];

export function verdict(command) {
  const normalized = typeof command === "string" ? command.trim() : "";
  if (!ALLOWED.test(normalized)) {
    return "revisor-codigo é somente leitura: só git diff, status, log ou show são permitidos.";
  }
  if (FORBIDDEN.some((pattern) => pattern.test(normalized))) {
    return "revisor-codigo é somente leitura: use um único comando git, sem operadores, parênteses, aspas, redirecionamento, --output, --ext-diff ou -c.";
  }
  return null;
}

function main() {
  let payload;
  try {
    payload = JSON.parse(readFileSync(0, "utf8"));
  } catch {
    process.stderr.write("readonly-git: entrada do hook inválida; comando bloqueado.\n");
    process.exit(2);
  }
  const reason = verdict(payload?.tool_input?.command);
  if (reason !== null) {
    process.stderr.write(`${reason}\n`);
    process.exit(2);
  }
  process.exit(0);
}

if (process.argv[1]?.endsWith("readonly-git.mjs")) {
  main();
}
