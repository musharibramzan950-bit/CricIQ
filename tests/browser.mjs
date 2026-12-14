import { chromium } from "playwright";
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
const base = process.env.TEST_URL || "http://127.0.0.1:8126";
mkdirSync("docs/screens", { recursive: true });
mkdirSync("work", { recursive: true });
const browser = await chromium.launch({
  channel: process.env.BROWSER || "chrome",
  headless: true,
});
const p = await browser.newPage({ viewport: { width: 1440, height: 970 } });
const errors = [];
p.setDefaultTimeout(15000);
p.on("pageerror", (e) => errors.push(e.message));
p.on("response", (r) => {
  if (r.status() >= 400 && r.status() !== 422)
    errors.push(r.url() + r.status());
});
p.on("dialog", (d) => d.accept());
const by = (name) => p.getByRole("button", { name, exact: true });
const click = async (name) => by(name).first().click();
const sel = async (name, v) =>
  p.getByLabel(name, { exact: true }).first().selectOption(v);
const wait = async (text) =>
  p
    .getByText(text, { exact: false })
    .filter({ visible: true })
    .first()
    .waitFor({ state: "visible" });
const snap = async (name, fullPage = false) => {
  await p.waitForTimeout(950);
  await p.screenshot({ path: "docs/screens/" + name + ".png", fullPage });
};
const page = async (name) => {
  if (p.viewportSize().width <= 1020) await click("Menu");
  await p.locator("aside").getByRole("button", { name, exact: true }).click();
  await p.getByRole("heading", { level: 1, name, exact: true }).waitFor();
  await p.waitForLoadState("networkidle");
  console.log("Visited", name, p.viewportSize().width);
};
try {
  await p.goto(base, { waitUntil: "networkidle" });
  await wait("Venue conditions");
  await snap("match");
  await p.getByTitle("Toggle sidebar").click();
  await p.getByTitle("Toggle sidebar").click();
  await click("Swap teams");
  assert.equal(
    await p.getByLabel("Team A", { exact: true }).inputValue(),
    "India",
  );
  await click("Swap teams");
  await sel("Team A", "Australia");
  await sel("Team A", "Pakistan");
  await sel("Toss winner", "Pakistan");
  await sel("Decision", "bat");
  await p.locator(".glass").click();
  await click("Suggest XI");
  await wait("11 / 11");
  await click("Apply lineups");
  await click("Predict Match");
  await by("Export report").waitFor();
  await click("Save prediction");
  await wait("Saved to predictions");
  await click("Export report");
  const download = p.waitForEvent("download");
  await p.getByText("PDF", { exact: true }).click();
  assert.ok((await download).suggestedFilename().endsWith(".pdf"));
  await page("Saved Predictions");
  await click("View");
  await click("Reopen match");
  await click("Prediction history");
  await wait("All history");
  await p.getByTitle("Delete", { exact: true }).first().click();
  await page("Dashboard");
  await wait("Historical coverage");
  await p.locator(".dashitem").first().click();
  await sel("Competition", "IPL");
  await wait("Mumbai Indians");
  await sel("Competition", "T20I");
  await wait("Venue conditions");
  await page("Live Predictor");
  await wait("Projected score");
  await p.route("https://score.test/state", (route) =>
    route.fulfill({
      status: 200,
      headers: { "Access-Control-Allow-Origin": "*" },
      json: { runs: 85, wickets: 2, overs: "10.0", target: 164 },
    }),
  );
  await p.getByText("Import score from an API").click();
  await p.getByLabel("Score endpoint").fill("https://score.test/state");
  await click("Import score");
  await wait("Score imported");
  await p.getByText("Import score from an API").click();
  await p.getByLabel("Overs", { exact: true }).fill("10.6");
  await wait("legal balls after");
  await p.getByLabel("Overs", { exact: true }).fill("11.2");
  await wait("Projected score");
  await sel("Striker", { index: 1 });
  await sel("Bowler", { index: 6 });
  await p.getByLabel("Runs", { exact: true }).fill("97");
  await wait("Projected score");
  await p.route("https://score.test/state", (route) =>
    route.fulfill({
      status: 200,
      headers: { "Access-Control-Allow-Origin": "*" },
      json: { runs: 85, wickets: 2, overs: "10.0", target: 164 },
    }),
  );
  await p.getByText("Import score from an API").click();
  await p.getByLabel("Score endpoint").fill("https://score.test/state");
  await click("Import score");
  await wait("Score imported");
  await p.getByText("Import score from an API").click();
  await p.getByLabel("Overs", { exact: true }).fill("12.1");
  await wait("Projected score");
  await snap("live");
  await click("First innings");
  await wait("Projected score");
  await click("Clear trail");
  await page("Match Simulator");
  await click("Simulate 10,000");
  await wait("Simulated replay");
  await click("Play");
  await p.waitForTimeout(800);
  await click("Pause");
  await click("Bowling");
  await wait("Econ");
  await click("Batting");
  await snap("simulation", true);
  await page("Player Analytics");
  await wait("Player forecast");
  await snap("players");
  await click("At venue");
  await click("Bowling");
  await sel("Pakistan player", { index: 2 });
  await page("Team Comparison");
  await wait("Team strengths");
  await snap("teams");
  await page("Playing XI");
  await wait("Recommended players");
  await click("Switch team");
  await wait("Recommended players");
  await click("Use XI in match predictor");
  await page("Tournament Simulator");
  await click("Simulate 2,000 tournaments");
  await wait("Simulated standings");
  await p.locator(".fixturegrid select").first().selectOption({ index: 1 });
  await click("Rerun scenarios");
  await wait("Simulated standings");
  await p.locator("h1").scrollIntoViewIfNeeded();
  await snap("tournament", true);
  await page("Model Lab");
  await wait("Model comparison");
  await p.getByRole("row").nth(2).click();
  await sel("Format", "ODI");
  await sel("Prediction stage", "Player");
  await wait("Interval coverage");
  await sel("Prediction stage", "Chase");
  await wait("Confusion matrix");
  await snap("models", true);
  await p.goto(base + "/docs", { waitUntil: "networkidle" });
  await wait("CricIQ");
  await p.goto(base, { waitUntil: "networkidle" });
  await page("Settings");
  await sel("Default competition", "BBL");
  await click("Save preferences");
  await p.reload({ waitUntil: "networkidle" });
  await page("Match Predictor");
  assert.equal(
    await p.getByLabel("Competition", { exact: true }).inputValue(),
    "BBL",
  );
  await sel("Competition", "T20I");
  for (const width of [390, 820]) {
    await p.setViewportSize({ width, height: width === 390 ? 844 : 1050 });
    for (const name of [
      "Match Predictor",
      "Live Predictor",
      "Match Simulator",
      "Player Analytics",
      "Team Comparison",
      "Playing XI",
      "Tournament Simulator",
      "Model Lab",
      "Saved Predictions",
      "Settings",
      "Dashboard",
    ]) {
      await page(name);
      await p.waitForTimeout(240);
      const over = await p.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth,
      );
      if (over > 1)
        errors.push("Overflow " + name + " " + width + " by " + over);
      if (name === "Match Predictor") await snap("match-" + width);
    }
  }
  assert.deepEqual(errors, []);
  console.log("All browser tests passed");
} catch (e) {
  console.error(e, errors);
  await p.screenshot({ path: "work/error.png" });
  process.exitCode = 1;
} finally {
  await browser.close();
}
