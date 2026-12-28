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

test("system health page shows factual components and redacted diagnostics", async ({
  page,
  request,
}) => {
  await bootstrap(request);
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN.email);
  await page.getByLabel("Password").fill(ADMIN.password);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/settings$/);
  await page.getByRole("link", { name: "System Health" }).first().click();
  await expect(page).toHaveURL(/\/settings\/system-health$/);
  await expect(page.getByRole("heading", { name: "Kesehatan Sistem" })).toBeVisible();
  for (const component of [
    "database",
    "storage",
    "queue",
    "ai_runtime",
    "cloud_connection",
    "backup",
    "license",
    "version",
  ]) {
    await expect(
      page.getByRole("cell", { name: component, exact: true }),
    ).toBeVisible();
  }
  await expect(page.getByText("NOT_CONFIGURED").first()).toBeVisible();
  await expect(page.getByRole("link", { name: "Unduh Diagnostik" })).toBeVisible();

  const diagResp = await page.request.get(`${API}/system/health/diagnostics`);
  expect(diagResp.status()).toBe(200);
  const diagText = await diagResp.text();
  expect(diagText).not.toContain(ADMIN.password);
  expect(diagText).not.toContain("e2e-boot-token");
  const diag = JSON.parse(diagText);
  expect(diag.components).toHaveLength(8);
  expect(diag.config).toBeTruthy();
  expect(diag.config.database_url).toBeTruthy();
  expect("bootstrap_token" in diag.config).toBe(false);
  expect("bootstrap_admin_password" in diag.config).toBe(false);
});

test("role without system.view sees permission state and API 403", async ({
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
      email: "healthops@example.com",
      display_name: "Health Ops",
      role_codes: ["operations"],
    },
  });
  expect(invite.status()).toBe(201);
  const token = (await invite.json()).invite_token as string;
  const accepted = await request.post(`${API}/auth/accept-invite`, {
    data: { token, password: "HealthOpsPassw0rd!" },
  });
  expect(accepted.status()).toBe(200);

  await page.goto("/login");
  await page.getByLabel("Email").fill("healthops@example.com");
  await page.getByLabel("Password").fill("HealthOpsPassw0rd!");
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/settings$/);
  await page.goto("/settings/system-health");
  await expect(
    page.getByText("Anda tidak memiliki izin melihat halaman ini."),
  ).toBeVisible();
  const status = await page.evaluate(async () => {
    const res = await fetch("/api/v1/system/health");
    return res.status;
  });
  expect(status).toBe(403);
});
