import { expect, test } from "@playwright/test";
import { available, loginAs, select } from "./helpers";

test("С-4: переміщення між складами і відмова при нестачі", async ({ page }) => {
  // склад Львів комірнику не видно, тому початковий залишок там дивиться адміністратор
  await loginAs(page, "admin@test.ua");
  const to = await available(page, "Склад Львів", "BM-001");
  await page.getByRole("button", { name: "Вийти" }).click();
  await loginAs(page, "keeper@test.ua");
  const from = await available(page, "Центральний склад", "BM-001");
  await page.getByRole("link", { name: "Нова операція" }).first().click();
  await page.getByRole("tab", { name: "Переміщення" }).click();
  await select(page, "Склад відправлення").selectOption({ label: "Центральний склад" });
  await select(page, "Склад призначення").selectOption({ label: "Склад Львів" });
  await select(page, "Товар 1").selectOption({ label: "BM-001 — Цемент М500, 25 кг" });
  await page.getByLabel(/^Кількість/).fill("20");
  await page.getByRole("button", { name: "Провести" }).click();
  await expect(page.locator(".success-box")).toContainText("Переміщення");
  expect(await available(page, "Центральний склад", "BM-001")).toBe(from - 20);

  // спроба перемістити більше, ніж є
  await select(page, "Склад відправлення").selectOption({ label: "Центральний склад" });
  await select(page, "Склад призначення").selectOption({ label: "Склад Львів" });
  await select(page, "Товар 1").selectOption({ label: "BM-001 — Цемент М500, 25 кг" });
  await page.getByLabel(/^Кількість/).fill("100000");
  await page.getByRole("button", { name: "Провести" }).click();
  await expect(page.locator(".error-box")).toContainText("Недостатньо товару BM-001");

  await page.getByRole("button", { name: "Вийти" }).click();
  await loginAs(page, "admin@test.ua");
  expect(await available(page, "Склад Львів", "BM-001")).toBe(to + 20);
});
