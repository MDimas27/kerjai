import fs from "node:fs";
import path from "node:path";

// Cleans ONLY e2e-scoped backup artifacts/databases; never dev data.
export default async function globalTeardown() {
  const backendDir = path.resolve(__dirname, "../../../backend");
  fs.rmSync(path.join(backendDir, "data", "e2e-backups"), {
    recursive: true,
    force: true,
  });
  fs.rmSync(path.join(backendDir, "data", "e2e-backup.key"), { force: true });
  for (const entry of fs.readdirSync(backendDir)) {
    if (/^e2e-.*\.db$/.test(entry)) {
      try {
        fs.rmSync(path.join(backendDir, entry), { force: true });
      } catch {
        // SQLite file may still be held by the webServer process on Windows;
        // it is ignored by .gitignore and safe to remove after shutdown.
      }
    }
  }
}
