import { expect, test } from "@playwright/test";
import { loginAs, select, suffix } from "./helpers";

test("С-2: менеджер додає товар до каталогу", async ({ page }) => {
  const n = suffix();
  await loginAs(page, "manager@test.ua");
  await page.getByRole("link", { name: "Товари" }).click();
  await page.getByRole("button", { name: "Додати товар" }).click();
  await page.getByLabel("Артикул").fill(`TL-${n}`);
  await page.getByLabel("Назва").fill(`Перфоратор ${n}`);
  await select(page, "Категорія").selectOption({ label: "Інструменти" });
  await select(page, "Одиниця").selectOption("pcs");
  await page.getByLabel("Мінімальний залишок").fill("3");
  await page.getByRole("button", { name: "Зберегти" }).click();
  await page.getByLabel("Пошук").fill(`TL-${n}`);
  await expect(page.getByRole("row", { name: new RegExp(`Перфоратор ${n}`) })).toBeVisible();

  // той самий артикул удруге – помилка
  await page.getByRole("button", { name: "Додати товар" }).click();
  await page.getByLabel("Артикул").fill(`TL-${n}`);
  await page.getByLabel("Назва").fill("Дубль");
  await page.getByRole("button", { name: "Зберегти" }).click();
  await expect(page.locator(".error-box")).toBeVisible();
});
