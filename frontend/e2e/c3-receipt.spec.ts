import { expect, test } from "@playwright/test";
import { available, loginAs, select, suffix } from "./helpers";

test("С-3: комірник оформлює надходження", async ({ page }) => {
  await loginAs(page, "keeper@test.ua");
  const before = await available(page, "Центральний склад", "EL-002");
  await page.getByRole("link", { name: "Нова операція" }).first().click();
  await page.getByRole("tab", { name: "Надходження" }).click();
  await select(page, "Склад").selectOption({ label: "Центральний склад" });
  await page.getByLabel("Номер документа").fill(`ПН-${suffix()}`);
  await select(page, "Товар 1").selectOption({ label: "EL-002 — Автоматичний вимикач 16 А" });
  await page.getByLabel(/^Кількість/).first().fill("25");
  await page.getByRole("button", { name: "+ Додати рядок" }).click();
  await select(page, "Товар 2").selectOption({ label: "EL-003 — Розетка подвійна" });
  await page.getByLabel(/^Кількість/).nth(1).fill("10");
  await page.getByRole("button", { name: "Провести" }).click();
  await expect(page.locator(".success-box")).toContainText("Надходження");
  expect(await available(page, "Центральний склад", "EL-002")).toBe(before + 25);

  await page.locator(".sidebar").getByRole("link", { name: "Журнал операцій" }).click();
  await expect(page.getByRole("row").nth(1)).toContainText("Надходження");
});
