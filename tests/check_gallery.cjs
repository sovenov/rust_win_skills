// Exercise the same trusted scenario as playwright-cli, without a server or network.
const { chromium } = require("playwright");
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const { pathToFileURL } = require("node:url");
const vm = require("node:vm");

async function main() {
  const run = vm.runInThisContext(readFileSync(resolve(__dirname, "gallery-check.js"), "utf8"),
                                 { filename: "gallery-check.js" });
  const browser = await chromium.launch();
  try {
    const context = await browser.newContext({ offline: true });
    const page = await context.newPage();
    page.setDefaultTimeout(8000);
    const file = resolve(__dirname, "../skills/rust-windows-ui-design/assets/gallery/index.html");
    await page.goto(pathToFileURL(file).href);
    const stats = await run(page);
    if (stats.combinations !== 480 || stats.native !== 24) throw Error("Incomplete matrix");
    console.log(stats);
  } finally {
    await browser.close();
  }
}
main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
