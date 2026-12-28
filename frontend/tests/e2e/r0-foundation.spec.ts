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

test.describe.configure({ mode: "serial" });

test("happy path: login, workspace, invite, assign role, master data, audit", async ({
  page,
  request,
}) => {
  await bootstrap(request);

  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN.email);
  await page.getByLabel("Password").fill(ADMIN.password);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/settings$/);
  await expect(page.getByText("E2E Company").first()).toBeVisible();

  // workspace & company: navigate from landing then create branch
  await page.getByRole("link", { name: "Workspace & Company" }).first().click();
  await expect(page).toHaveURL(/\/settings\/workspace/);
  await page.getByLabel("Nama cabang").fill("Gudang E2E");
  await page.getByRole("button", { name: "Tambah" }).click();
  await expect(page.getByText("Gudang E2E")).toBeVisible();

  // users: invite + assign role
  await page.getByRole("link", { name: "Pengguna" }).click();
  await page.getByLabel("Email").fill("staff@example.com");
  await page.getByLabel("Nama").fill("Staff E2E");
  await page.getByRole("button", { name: "Undang pengguna" }).click();
  const inviteCode = page.locator("code");
  await expect(inviteCode).toContainText("/accept-invite?token=");
  const inviteText = (await inviteCode.textContent()) ?? "";
  const token = inviteText.split("token=")[1];

  const accept = await request.post(`${API}/auth/accept-invite`, {
    data: { token, password: "StaffPassw0rd!!" },
  });
  expect(accept.status()).toBe(200);

  const staffRow = page.locator("tr", { hasText: "staff@example.com" });
  await staffRow.getByRole("combobox").selectOption("auditor");
  await staffRow.getByRole("button", { name: "Tetapkan role" }).click();
  await expect(page.getByText("Tetapkan role tersimpan")).toBeVisible();

  // master data: create UOM then item
  await page.getByRole("link", { name: "Master Data" }).click();
  await page.getByRole("button", { name: "Unit (UOM)" }).click();
  await page.getByLabel("Kode", { exact: true }).fill("PCS");
  await page.getByLabel("Nama", { exact: true }).fill("Pieces");
  await page.getByRole("button", { name: "Tambah" }).click();
  await expect(page.getByRole("cell", { name: "PCS" })).toBeVisible();
  await page.getByRole("button", { name: "Item", exact: true }).click();
  await page.getByLabel("Kode", { exact: true }).fill("ITM-001");
  await page.getByLabel("Nama", { exact: true }).fill("Item E2E");
  await page.getByLabel("Unit dasar (kode UOM)").selectOption({ label: "PCS - Pieces" });
  await page.getByRole("button", { name: "Tambah" }).click();
  await expect(page.getByRole("cell", { name: "ITM-001" })).toBeVisible();

  // audit trail records the actions
  await page.getByRole("link", { name: "Audit & Keamanan" }).click();
  await expect(page.getByText("create").first()).toBeVisible();
  await expect(page.getByText("LOGIN_SUCCESS").first()).toBeVisible();
});

test("exception: invalid login shows Indonesian error and auditor sees limited nav", async ({
  page,
}) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN.email);
  await page.getByLabel("Password").fill("WrongPassword123!");
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page.locator('p[role="alert"]')).toContainText("Email atau password salah.");

  await page.getByLabel("Password").fill("StaffPassw0rd!!");
  await page.getByLabel("Email").fill("staff@example.com");
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/settings$/);
  // staff has auditor role: landing is permission-aware (no 403 error state)
  await expect(page.getByRole("heading", { name: "Beranda" })).toBeVisible();
  await expect(page.locator('p[role="alert"]')).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Audit & Keamanan" }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: "Pengguna" })).not.toBeVisible();
  await page.goto("/settings/users");
  await expect(page.locator('p[role="alert"]')).toContainText("Terjadi kesalahan");
});

test("exception: repeated failed logins are rate limited", async ({ page }) => {
  await page.goto("/login");
  for (let i = 0; i < 5; i += 1) {
    await page.getByLabel("Email").fill("ratelimit@example.com");
    await page.getByLabel("Password").fill("WrongPassword123!");
    await page.getByRole("button", { name: "Masuk" }).click();
    await expect(page.locator('p[role="alert"]')).toContainText("Email atau password salah.");
  }
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page.locator('p[role="alert"]')).toContainText("Terlalu banyak percobaan login");
});
