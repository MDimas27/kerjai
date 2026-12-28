import fs from "node:fs";
import path from "node:path";
import { randomBytes } from "node:crypto";
import { defineConfig } from "@playwright/test";

const backendDir = path.resolve(__dirname, "../backend");
const frontendDir = __dirname;
// FR-102 AC-1/AC-5; ADR-014: e2e backend runs with encryption configured.
// Key file lives outside backup_root; cleanup is scoped to e2e paths only
// (never touch dev data/documents or data/backups) + global-teardown.ts.
const backupRoot = path.join(backendDir, "data", "e2e-backups");
const backupKeyPath = path.join(backendDir, "data", "e2e-backup.key");
fs.rmSync(backupRoot, { recursive: true, force: true });
fs.rmSync(backupKeyPath, { force: true });
fs.mkdirSync(backupRoot, { recursive: true });
fs.writeFileSync(backupKeyPath, `${randomBytes(32).toString("hex")}\n`, {
  encoding: "ascii",
  mode: 0o600,
});
const python =
  process.env.KERJAI_E2E_PYTHON ??
  (process.platform === "win32"
    ? path.join(backendDir, ".venv", "Scripts", "python.exe")
    : path.join(backendDir, ".venv", "bin", "python"));
// Fresh SQLite DB per run locally; CI provides KERJAI_E2E_DATABASE_URL (PostgreSQL).
const dbFile = `e2e-${Date.now()}.db`;
const databaseUrl =
  process.env.KERJAI_E2E_DATABASE_URL ?? `sqlite:///./${dbFile}`;

export default defineConfig({
  testDir: "./tests/e2e",
  globalTeardown: "./tests/e2e/global-teardown.ts",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: "http://127.0.0.1:3000",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: `"${python}" -m alembic upgrade head && "${python}" -m uvicorn app.main:app --host 127.0.0.1 --port 8000`,
      cwd: backendDir,
      port: 8000,
      reuseExistingServer: false,
      timeout: 60_000,
      env: {
        KERJAI_DATABASE_URL: databaseUrl,
        KERJAI_BOOTSTRAP_TOKEN: "e2e-boot-token",
        KERJAI_BOOTSTRAP_ADMIN_PASSWORD: "E2eBootstrapPass!",
        KERJAI_PASSWORD_MIN_LENGTH: "12",
        KERJAI_LOGIN_RATE_LIMIT_MAX_ATTEMPTS: "5",
        KERJAI_COOKIE_SECURE: "false",
        KERJAI_BACKUP_ROOT: backupRoot,
        KERJAI_BACKUP_ENCRYPTION_KEY_PATH: backupKeyPath,
        KERJAI_BACKUP_ENCRYPTION_ALGORITHM: "aes-256-gcm",
      },
    },
    {
      command: "npx next dev -p 3000 -H 127.0.0.1",
      cwd: frontendDir,
      port: 3000,
      reuseExistingServer: false,
      timeout: 120_000,
      env: {
        KERJAI_API_ORIGIN: "http://127.0.0.1:8000",
      },
    },
  ],
});
