import { expect, test } from "@playwright/test";
import { available, loginAs, select, suffix } from "./helpers";

test("С-5: менеджер резервує товар, комірник відвантажує", async ({ page }) => {
  const order = `ЗМ-${suffix()}`;
  await loginAs(page, "manager@test.ua");
  const before = await available(page, "Центральний склад", "PT-001");
  await page.getByRole("link", { name: "Резерви" }).click();
  await page.getByLabel("Номер замовлення").fill(order);
  await select(page, "Склад").selectOption({ label: "Центральний склад" });
  await select(page, "Товар").selectOption({ label: "PT-001 — Фарба інтер'єрна біла, 10 л" });
  await page.getByLabel("Кількість").fill("6");
  await page.getByRole("button", { name: "Зарезервувати" }).click();
  await expect(page.getByRole("row", { name: new RegExp(order) })).toContainText("Активний");
  expect(await available(page, "Центральний склад", "PT-001")).toBe(before - 6);

  await page.getByRole("button", { name: "Вийти" }).click();
  await loginAs(page, "keeper@test.ua");
  await page.getByRole("link", { name: "Резерви" }).click();
  const row = page.getByRole("row", { name: new RegExp(order) });
  await row.getByRole("button", { name: "Відвантажити" }).click();
  await expect(row).toHaveCount(0);
  await select(page, "Статус").selectOption("ISSUED");
  await expect(page.getByRole("row", { name: new RegExp(order) })).toContainText("Відвантажено");
});
