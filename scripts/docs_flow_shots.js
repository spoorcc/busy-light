// SPDX-License-Identifier: Apache-2.0
// Screenshots of the web interface prototype for the how-to guides (SYS-014, SYS-015, SYS-016).
// Usage: NODE_PATH=$(npm root -g) node scripts/docs_flow_shots.js [outdir]
// Each step opens one screen of docs/site/_static/web/index.html by its URL hash, as a phone-width frame.
const path = require("path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const PAGE = "file://" + path.join(ROOT, "docs/site/_static/web/index.html");
const OUT = path.resolve(process.argv[2] || path.join(ROOT, "docs/site/_art/flow"));

// name, hash, optional action before the shot
const STEPS = [
  ["01-sign-in", "login", null],
  ["02-status", "status", null],
  ["03-sources", "sources", null],
  ["04-jenkins-job", "jenkins", null],
  ["05-push-from-a-server", "push", null],
  ["06-microsoft-teams", "teams", null],
];

(async () => {
  const fs = require("fs");
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 420, height: 900 }, deviceScaleFactor: 2 });
  for (const [name, hash] of STEPS) {
    await page.goto(PAGE + "#" + hash, { waitUntil: "load" });
    await page.waitForTimeout(300);
    const el = await page.$("#page");
    await el.screenshot({ path: path.join(OUT, name + ".png") });
    console.log(path.join(OUT, name + ".png"));
  }
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
