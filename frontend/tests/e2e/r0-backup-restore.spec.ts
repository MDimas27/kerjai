import { expect, test, type APIRequestContext } from "@playwright/test";

const API = "http://127.0.0.1:8000/api/v1";
const ADMIN = { email: "admin@example.com", password: "E2eBootstrapPass!" };

async function bootstrap(request: APIRequestContext) {
  const resp = await request.post(`${API}/auth/setup/bootstrap`, {
    headers: { "X-Bootstrap-Token": "e2e-boot-token" },
    data: {
      email: ADMIN.email,
      display_name: "Admin E2E",
      workspace_name: "Workspace E2E",
      company: {
        legal_name: "PT E2E",
        display_name: "E2E Company",
        base_currency: "IDR",
        timezone: "Asia/Jakarta",
      },
    },
  });
  expect([201, 409]).toContain(resp.status());
}

test("backup page shows encrypted verified runs and triggers backup/drill", async ({
  page,
  request,
}) => {
  await bootstrap(request);
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN.email);
  await page.getByLabel("Password").fill(ADMIN.password);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/settings$/);
  await page.getByRole("link", { name: "Backup & Restore" }).first().click();
  await expect(page).toHaveURL(/\/settings\/backup$/);
  await expect(
    page.getByRole("heading", { name: "Backup & Restore", exact: true }),
  ).toBeVisible();

  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Jalankan Backup" }).click();
  const latestRow = page.locator("tbody tr", { hasText: "BACKUP" }).first();
  await expect(latestRow).toContainText("VERIFIED");
  await expect(latestRow).toContainText("ENCRYPTED");
  await expect(latestRow).toContainText("PASSED");
  await expect(page.getByText(/TODO-DECISION\(OQ1\)/)).toHaveCount(0);

  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Jalankan Restore Drill" }).click();
  const drillRow = page.locator("tbody tr", { hasText: "RESTORE_DRILL" }).first();
  await expect(drillRow).toBeVisible();
  await expect(drillRow).toContainText("VERIFIED");
  await expect(drillRow).toContainText("PASSED");

  const statusResp = await page.request.get(`${API}/backup/status`);
  expect(statusResp.status()).toBe(200);
  const status = await statusResp.json();
  expect(status.last_backup).not.toBeNull();
  expect(status.last_restore_drill).not.toBeNull();
  expect(status.last_backup.encryption_status).toBe("ENCRYPTED");
  expect(status.last_backup.encryption_algorithm).toBe("aes-256-gcm");
  expect(status.last_restore_drill.status).toBe("VERIFIED");
  expect(status.last_restore_drill.result_summary.decrypted).toBe(true);
  expect(status.backup_component_status).toBe("OK");

  const runsResp = await page.request.get(`${API}/backup/runs`);
  expect(runsResp.status()).toBe(200);
  const runsText = await runsResp.text();
  expect(runsText).not.toContain(ADMIN.password);
  expect(runsText).not.toContain("e2e-boot-token");
});

test("role without backup permissions gets permission state and API 403", async ({
  page,
  request,
}) => {
  await bootstrap(request);
  const login = await request.post(`${API}/auth/login`, { data: ADMIN });
  expect(login.status()).toBe(200);
  const csrf = (await login.json()).csrf_token as string;
  const invite = await request.post(`${API}/identity/users`, {
    headers: { "X-CSRF-Token": csrf },
    data: {
      email: "backupops@example.com",
      display_name: "Backup Ops",
      role_codes: ["operations"],
    },
  });
  expect(invite.status()).toBe(201);
  const token = (await invite.json()).invite_token as string;
  const accepted = await request.post(`${API}/auth/accept-invite`, {
    data: { token, password: "BackupOpsPassw0rd!" },
  });
  expect(accepted.status()).toBe(200);

  await page.goto("/login");
  await page.getByLabel("Email").fill("backupops@example.com");
  await page.getByLabel("Password").fill("BackupOpsPassw0rd!");
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/settings$/);
  await page.goto("/settings/backup");
  await expect(
    page.getByText("Anda tidak memiliki izin melihat halaman ini."),
  ).toBeVisible();
  const status = await page.evaluate(async () => {
    const res = await fetch("/api/v1/backup/status");
    return res.status;
  });
  expect(status).toBe(403);
});
