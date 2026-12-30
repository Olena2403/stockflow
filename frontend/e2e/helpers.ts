import { expect, Page } from "@playwright/test";

export async function loginAs(page: Page, email: string, password = "password123") {
  await page.goto("/login");
  await page.getByLabel("Електронна пошта").fill(email);
  await page.getByLabel("Пароль").fill(password);
  await page.getByRole("button", { name: "Увійти" }).click();
  await expect(page.getByRole("button", { name: "Вийти" })).toBeVisible();
}

export const suffix = () => Date.now().toString().slice(-6);

/** Доступна кількість товару на складі за даними API (через токен поточної сесії). */
export async function available(page: Page, warehouse: string, sku: string): Promise<number> {
  const rows = await page.evaluate(async () => {
    const t = JSON.parse(localStorage.getItem("stockflow.tokens")!);
    const r = await fetch("/api/v1/stock", { headers: { Authorization: `Bearer ${t.access_token}` } });
    return r.json();
  });
  const row = rows.find((r: { warehouse_name: string; sku: string }) => r.warehouse_name === warehouse && r.sku === sku);
  return row ? Number(row.available) : 0;
}

/** Випадаючий список за підписом поля (підпис <label> містить і текст варіантів, тому getByLabel тут не підходить). */
export function select(page: Page, label: string) {
  return page.locator("label.field").filter({ has: page.locator("span").getByText(label, { exact: true }) }).locator("select");
}
