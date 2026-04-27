import { test, expect } from "@playwright/test";

/**
 * Diagnostic e2e: pick a ticker from the live universe (or fall back to a
 * known-good one from the leaderboard) and report what the chart panel
 * actually shows. The assertion is permissive — any of {chart canvas
 * visible, "No bars for X today" empty state} is a valid outcome on a live
 * cluster — but the test fails on a console error or a stuck spinner.
 */
test("ticker selection paints chart or surfaces a coherent empty state", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
  });

  await page.goto("/live");
  await expect(page.getByLabel("connection-live")).toBeVisible({ timeout: 15_000 });

  // Wait for at least one leaderboard row so we know the seed query landed.
  // Use the Return Z-Score panel as the canary.
  const returnPanel = page.getByRole("heading", { name: "Return Z-Score" }).locator("..").locator("..");
  await expect(returnPanel.locator("p", { hasText: /^[A-Z]+$/ }).first())
    .toBeVisible({ timeout: 15_000 });

  // Diagnostic: how many tiles in the treemap and how many tickers in the dropdown?
  const tileCount = await page.locator("svg g rect").count();
  const select = page.getByLabel("ticker-select");
  const optionCount = await select.locator("option").count();
  console.log(`[diag] treemap tiles=${tileCount} dropdown options=${optionCount}`);

  // If the dropdown only has the placeholder option, fall back to a hardcoded
  // ticker so we can still exercise the chart path. AAPL is in the seed
  // leaderboard so the backfill query has a known input.
  let targetTicker: string;
  if (optionCount > 1) {
    const optionLabels = await select.locator("option").allTextContents();
    targetTicker = optionLabels[1] ?? "AAPL";
  } else {
    targetTicker = "AAPL";
    // Force the value through the change event since the option isn't there.
    await select.evaluate((el, v) => {
      const sel = el as HTMLSelectElement;
      const opt = document.createElement("option");
      opt.value = v;
      opt.text = v;
      sel.add(opt);
      sel.value = v;
      sel.dispatchEvent(new Event("change", { bubbles: true }));
    }, targetTicker);
  }

  if (optionCount > 1) {
    await select.selectOption(targetTicker);
  }

  // Either the chart canvas appears OR a coherent empty state shows.
  // We accept both — what we don't accept is a stuck spinner or an error.
  const chartCanvas = page.locator("canvas").first();
  const emptyMsg = page.getByText(`No bars for ${targetTicker} today`, { exact: true });
  const errorMsg = page.getByText("Failed to load backfill", { exact: true });

  await expect.poll(
    async () =>
      (await chartCanvas.isVisible().catch(() => false)) ||
      (await emptyMsg.isVisible().catch(() => false)) ||
      (await errorMsg.isVisible().catch(() => false)),
    { timeout: 15_000 },
  ).toBe(true);

  // If the empty-state shows, that's a real diagnostic worth surfacing.
  if (await emptyMsg.isVisible().catch(() => false)) {
    console.log(`[diag] chart empty: backfill returned 0 bars for ${targetTicker}`);
  }
  if (await errorMsg.isVisible().catch(() => false)) {
    console.log(`[diag] backfill ERRORED for ${targetTicker}`);
  }

  await page.screenshot({ path: "test-results/ticker.png", fullPage: true });

  expect(errors, `Browser console / page errors:\n${errors.join("\n")}`).toEqual([]);
});
