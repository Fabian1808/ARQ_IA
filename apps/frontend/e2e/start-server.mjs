import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "../../..");
const port = process.env.ARQAI_E2E_PORT ?? "8010";
const candidates = [
  process.env.ARQAI_PYTHON,
  path.join(root, ".venv", "Scripts", "python.exe"),
  path.join(root, ".venv", "bin", "python"),
].filter(Boolean);
const python =
  candidates.find((candidate) => candidate && existsSync(candidate)) ?? "python";

const child = spawn(
  python,
  [path.join(root, "scripts", "e2e_server.py"), "--port", port],
  { cwd: root, stdio: "inherit", env: process.env },
);

const stop = () => {
  if (!child.killed) {
    child.kill();
  }
};

process.on("SIGTERM", stop);
process.on("SIGINT", stop);
child.on("exit", (code) => {
  process.exit(code ?? 0);
});
