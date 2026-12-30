import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("С-6: менеджер переглядає звіти і вивантажує CSV", async ({ page }) => {
  await loginAs(page, "manager@test.ua");
  await expect(page.locator(".stat.warn")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Товари нижче мінімального залишку" })).toBeVisible();

  await page.getByRole("link", { name: "Звіти" }).click();
  await page.getByLabel("Лише нижче мінімуму").check();
  await expect(page.getByText("Замало").first()).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Експорт CSV" }).click();
  expect((await download).suggestedFilename()).toBe("stock.csv");

  await page.getByRole("button", { name: "Рух за період" }).click();
  await expect(page.getByRole("columnheader", { name: "Надійшло" })).toBeVisible();
  await expect(page.getByRole("row")).not.toHaveCount(1);
});
