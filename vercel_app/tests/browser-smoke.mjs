// Runs against real Next servers; requires Playwright installed in a separate tool directory.
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { pathToFileURL } from "node:url";
const { chromium } = await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
const base = process.env.DYNNAV_TEST_URL ?? "http://127.0.0.1:3100";
const dir = process.env.DYNNAV_SCREENSHOT_DIR ?? "browser-artifacts";
await mkdir(dir, { recursive: true });
const browser = await chromium.launch({ headless: true });
try {
  for (const width of [390, 768, 1440]) {
    const page = await browser.newPage({ viewport: { width, height: 900 } });
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("response", r => { if (r.status() >= 400 && r.url().startsWith(base)) errors.push(r.status() + " " + r.url()); });
    const response = await page.goto(base, { waitUntil: "networkidle" });
    assert.equal(response.status(), 200);
    await page.getByRole("link", { name: "Synthetic A* Demo" }).click();
    await page.getByRole("heading", { name: "Interactive Grid Simulation" }).waitFor();
    assert.equal(await page.getByRole("group", {name: "Editable occupancy grid"}).getByRole("button").count(), 100);
    const cell = page.getByRole("button", { name: /^Cell 1:/ });
    assert.equal(await cell.getAttribute("aria-pressed"), "false");
    await cell.click();
    assert.equal(await cell.getAttribute("aria-pressed"), "true");
    await page.getByRole("button", { name: "Reset Scenario" }).click();
    assert.equal(await cell.getAttribute("aria-pressed"), "false");
    await page.getByRole("button", { name: "Run Dynamic Reroute" }).click();
    await page.getByRole("log").getByText(/Dynamic obstacle injected/).waitFor();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
    assert.equal(overflow, false, "Horizontal overflow at " + width);
    await page.screenshot({path: dir + "/simulation-" + width + ".png", fullPage: true});
    await page.getByRole("link", { name: /Back to Home/ }).click();
    await page.getByRole("link", { name: "Recorded evidence C00–C27" }).click();
    await page.waitForURL("**/evidence");
    const search = page.getByRole("searchbox", { name: "Search evidence" });
    await page.getByRole("status").filter({hasText: "28 of 28 contribution records shown"}).waitFor();
    await search.fill("C00");
    await page.getByRole("status").filter({hasText: "1 of 28 contribution records shown"}).waitFor();
    await page.getByRole("article").getByRole("heading", { name: /^C00 ·/ }).waitFor();
    await page.getByLabel("Archive review").selectOption("reviewed");
    await page.getByRole("status").filter({hasText: "1 of 28 contribution records shown"}).waitFor();
    await page.getByLabel("Archive review").selectOption("not-marked");
    await page.getByRole("status").filter({hasText: "0 of 28 contribution records shown"}).waitFor();
    await page.getByLabel("Archive review").selectOption("all");
    await search.fill("no-such-evidence-fixture");
    await page.getByText("No evidence records match these filters.").waitFor();
    await page.getByRole("button", { name: "Clear filters" }).click();
    await page.getByRole("status").filter({hasText: "28 of 28 contribution records shown"}).waitFor();
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1), false, "Evidence catalogue overflow at " + width);
    assert.equal(errors.length, 0, errors.join("\n"));
    console.log(JSON.stringify({ url: base, width, height: 900, commit: process.env.GITHUB_SHA ?? null, browser: browser.version(), result: "PASS", errors }));
    await page.close();
  }
} finally { await browser.close(); }
