const { test, expect } = require("@playwright/test");

const BASE_URL = process.env.BASE_URL || "http://localhost:5173";
const E2E_USER = process.env.E2E_USER;
const E2E_PASSWORD = process.env.E2E_PASSWORD;

test("BUG-006: con un token alterado el dashboard debe redirigir al login", async ({ page }) => {
  test.skip(!E2E_USER || !E2E_PASSWORD, "Falta E2E_USER o E2E_PASSWORD");

  await page.goto(`${BASE_URL}/login`);
  await page.getByRole("textbox", { name: "conductor@tuempresa" }).fill(E2E_USER);
  await page.getByRole("textbox", { name: "••••" }).fill(E2E_PASSWORD);
  await page.getByRole("button", { name: "INICIAR SESIÓN" }).click();
  await page.waitForURL(/dashboard/);

  await page.evaluate(() => {
    const token = localStorage.getItem("token");
    localStorage.setItem("token", token.slice(0, -5) + "XXXXX");
  });
  await page.reload();

  await expect(page).toHaveURL(/login/, { timeout: 10000 });
  await expect(page.getByText(/Tu sesión no es válida o expiró/)).toBeVisible();
});