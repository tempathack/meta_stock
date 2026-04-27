import { test, expect } from "@playwright/test";

test("live page boots, leaderboards render, pill shows Live, no console errors", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
  });

  await page.goto("/live");

  // Status pill: green Live within 15s of WS connecting.
  const pill = page.getByLabel("connection-live");
  await expect(pill).toBeVisible({ timeout: 15_000 });

  // Ticker dropdown is present.
  const select = page.getByLabel("ticker-select");
  await expect(select).toBeVisible();

  // All three leaderboard headers render (data presence depends on fixture state;
  // this spec just asserts the panels mount and request).
  for (const heading of ["Return Z-Score", "Volume Spike", "Gap"]) {
    await expect(page.getByText(heading, { exact: true })).toBeVisible();
  }

  // ChartPanel empty state (no ticker selected yet).
  await expect(page.getByText("Select a ticker to view bars", { exact: true })).toBeVisible();

  // TA picker default selections present (3 defaults from selectionStore).
  await expect(page.getByLabel("trend_sma_fast")).toBeChecked();
  await expect(page.getByLabel("trend_ema_slow")).toBeChecked();
  await expect(page.getByLabel("momentum_rsi")).toBeChecked();

  await page.screenshot({ path: "test-results/smoke.png", fullPage: true });

  expect(errors, `Browser console / page errors: ${errors.join("\n")}`).toEqual([]);
});
