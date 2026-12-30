import { expect, test } from "@playwright/test";
import { loginAs, select, suffix } from "./helpers";

test("С-1: адміністратор створює склад і комірника", async ({ page }) => {
  const n = suffix();
  await loginAs(page, "admin@test.ua");
  await page.getByRole("link", { name: "Склади" }).click();
  await page.getByLabel("Код").fill(`OD-${n}`);
  await page.getByLabel("Назва").fill(`Склад Одеса ${n}`);
  await page.getByLabel("Адреса").fill("Одеса, вул. Портова, 5");
  await page.getByRole("button", { name: "Створити склад" }).click();
  await expect(page.getByRole("cell", { name: `Склад Одеса ${n}` })).toBeVisible();

  await page.getByRole("link", { name: "Користувачі" }).click();
  await page.getByLabel("ПІБ").fill(`Олег Коваль ${n}`);
  await page.getByLabel("Електронна пошта").fill(`keeper.${n}@test.ua`);
  await page.getByLabel("Пароль").fill("password123");
  await select(page, "Роль").selectOption("STOREKEEPER");
  await page.getByLabel(`Склад Одеса ${n}`).check();
  await page.getByRole("button", { name: "Створити", exact: true }).click();
  await expect(page.getByRole("row", { name: new RegExp(`Олег Коваль ${n}`) })).toContainText(`Склад Одеса ${n}`);

  await page.getByRole("button", { name: "Вийти" }).click();
  await loginAs(page, `keeper.${n}@test.ua`);
  await page.getByRole("link", { name: "Нова операція" }).first().click();
  // комірнику доступний лише закріплений за ним склад
  await expect(select(page, "Склад").locator("option")).toHaveText(["Оберіть склад", `Склад Одеса ${n}`]);
});
