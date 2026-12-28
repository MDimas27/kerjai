import crypto from "node:crypto";
import fs from "node:fs";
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

test("documents storage: upload, detail/version, download, deactivate", async ({
  page,
  request,
}) => {
  await bootstrap(request);
  await page.goto("/login");
  await page.getByLabel("Email").fill(ADMIN.email);
  await page.getByLabel("Password").fill(ADMIN.password);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/settings$/);
  await page.getByRole("link", { name: "Dokumen" }).first().click();
  await expect(page).toHaveURL(/\/documents$/);

  await page.getByLabel("Nama dokumen").fill("Dokumen E2E");
  await page
    .getByLabel("File")
    .setInputFiles({ name: "doc.txt", mimeType: "text/plain", buffer: Buffer.from("hello e2e") });
  await page.getByRole("button", { name: "Unggah Dokumen" }).click();
  const row = page.locator("tr", { hasText: "Dokumen E2E" });
  await expect(row).toBeVisible();
  await expect(row).toContainText("NOT_SCANNED");

  await row.getByRole("button", { name: "Detail" }).click();
  await expect(page.getByText(/v1 ·/)).toBeVisible();

  const [download] = await Promise.all([
    page.waitForEvent("download"),
    row.getByRole("link", { name: "Unduh" }).click(),
  ]);
  expect(download.suggestedFilename()).toBeTruthy();
  const downloadedPath = await download.path();
  expect(downloadedPath).toBeTruthy();
  expect(fs.readFileSync(downloadedPath as string, "utf8")).toBe("hello e2e");
  const listResp = await page.request.get(`${API}/documents`);
  const docs = (await listResp.json()).data as { id: string }[];
  const uploadedId = docs[0].id;
  const apiDownload = await page.request.get(`${API}/documents/${uploadedId}/download`);
  expect(apiDownload.headers()["x-checksum-sha256"]).toBe(
    crypto.createHash("sha256").update("hello e2e").digest("hex"),
  );

  page.once("dialog", (dialog) => dialog.accept("tidak dipakai lagi"));
  await row.getByRole("button", { name: "Nonaktifkan" }).click();
  await expect(row).toContainText("INACTIVE");
});

test("limited role cannot upload (403) and sees no upload button", async ({
  page,
  request,
}) => {
  await bootstrap(request);
  const login = await request.post(`${API}/auth/login`, {
    data: { email: ADMIN.email, password: ADMIN.password },
  });
  expect(login.status()).toBe(200);
  const csrf = (await login.json()).csrf_token as string;
  const invite = await request.post(`${API}/identity/users`, {
    headers: { "X-CSRF-Token": csrf },
    data: {
      email: "docops@example.com",
      display_name: "Doc Ops",
      role_codes: ["operations"],
    },
  });
  expect(invite.status()).toBe(201);
  const token = (await invite.json()).invite_token as string;
  const accepted = await request.post(`${API}/auth/accept-invite`, {
    data: { token, password: "DocOpsPassw0rd!!" },
  });
  expect(accepted.status()).toBe(200);

  await page.goto("/login");
  await page.getByLabel("Email").fill("docops@example.com");
  await page.getByLabel("Password").fill("DocOpsPassw0rd!!");
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/settings$/);
  await page.goto("/documents");
  await expect(page.getByRole("heading", { name: "Dokumen", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Unggah Dokumen" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Nonaktifkan" })).toHaveCount(0);

  const status = await page.evaluate(async () => {
    const csrfCookie = document.cookie
      .split("; ")
      .find((row) => row.startsWith("kerjai_csrf="))
      ?.split("=")[1];
    const form = new FormData();
    form.append("name", "Tidak Boleh");
    form.append("file", new File(["x"], "x.txt", { type: "text/plain" }));
    const res = await fetch("/api/v1/documents", {
      method: "POST",
      body: form,
      headers: {
        "X-CSRF-Token": decodeURIComponent(csrfCookie ?? ""),
        "Idempotency-Key": "denied-1",
      },
    });
    return res.status;
  });
  expect(status).toBe(403);
});
