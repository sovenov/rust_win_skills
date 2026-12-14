#!/usr/bin/env node
// A trusted local prototype and a data-only interaction plan. No persistent profile.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {chromium} = require("playwright");
const origin = "https://fixture.invalid";
const types = {".html":"text/html", ".css":"text/css", ".js":"text/javascript", ".mjs":"text/javascript",
  ".png":"image/png", ".jpg":"image/jpeg", ".jpeg":"image/jpeg", ".svg":"image/svg+xml",
  ".webp":"image/webp", ".json":"application/json", ".woff2":"font/woff2", ".woff":"font/woff",
  ".ttf":"font/ttf", ".ico":"image/x-icon"};

function label(value) {
  if (typeof value !== "string" || !/^[a-z][a-z0-9-]{0,47}$/.test(value)) throw Error("Invalid plan ID");
  return value;
}

// Route only reviewed static assets in the fixture root. No server or network fallback.
async function installRoutes(context, root, errors) {
  await context.routeWebSocket("**/*", socket => {
    errors.push("WebSocket request");
    socket.close();
  });
  await context.route("**/*", async route => {
    try {
      const url = new URL(route.request().url());
      const name = decodeURIComponent(url.pathname.slice(1));
      const type = types[path.extname(name).toLowerCase()];
      if (url.origin !== origin || !type || route.request().method() !== "GET" ||
          name.includes(":") || name.includes("\\") || name.split("/").some(p => p.startsWith("."))) {
        throw Error("Unsupported request");
      }
      const file = fs.realpathSync(path.resolve(root, name));
      const relative = path.relative(root, file);
      if (relative.startsWith("..") || path.isAbsolute(relative) || !fs.statSync(file).isFile()) {
        throw Error("File outside fixture");
      }
      await route.fulfill({path:file, contentType:type});
    } catch {
      errors.push("Blocked or missing asset");
      await route.abort();
    }
  });
}

async function measure(page, selectors) {
  // Store only selected elements. Screenshots and extracted text may still be private.
  return page.evaluate(async selectors => {
    await document.fonts.ready;
    await Promise.all([...document.images].filter(img => img.currentSrc).map(img => img.decode()));
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    const styles = ["display","position","fontFamily","fontSize","fontWeight","lineHeight",
      "letterSpacing","textAlign","color","backgroundColor","borderRadius","borderWidth",
      "padding","margin","gap","gridTemplateColumns","flexDirection","overflow","boxShadow","transform"];
    const elements = {};
    for (const key of selectors) {
      const matches = document.querySelectorAll(key);
      if (matches.length !== 1) throw Error("Expected exactly one " + key);
      const node = matches[0], css = getComputedStyle(node);
      const {x,y,width,height} = node.getBoundingClientRect();
      const visible = Boolean(node.getClientRects().length && width && height &&
        css.visibility !== "hidden" && css.visibility !== "collapse" && +css.opacity !== 0);
      elements[key] = {bounds:[x,y,width,height], visible, focused:node === document.activeElement,
        text:node.innerText, overflow:[node.scrollWidth > node.clientWidth,node.scrollHeight > node.clientHeight],
        styles:Object.fromEntries(styles.map(k => [k,css[k]]))};
    }
    return {viewport:[innerWidth,innerHeight], scale:devicePixelRatio,
      scroll:[scrollX,scrollY], content:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],
      locale:navigator.language, elements};
  }, selectors);
}

async function perform(page, [op, target, value]) {
  if (op === "key") await page.keyboard.press(target);
  else if (op === "click") await page.locator(target).click();
  else if (op === "hover") await page.locator(target).hover();
  else if (op === "fill") await page.locator(target).fill(value);
  else if (op === "visible") await page.locator(target).waitFor({state:"visible"});
  else if (op === "hidden") await page.locator(target).waitFor({state:"hidden"});
  else throw Error("Unknown action " + op);
}

async function capture(entry, planFile, output) {
  const input = fs.realpathSync(entry), root = path.dirname(input);
  const plan = JSON.parse(fs.readFileSync(planFile,"utf8"));
  if (!plan.states?.length || !plan.selectors?.length || !Object.keys(plan.viewports).length ||
      !plan.scales?.length) throw Error("Empty plan");
  fs.mkdirSync(output);  // Never overwrite a baseline.
  const browser = await chromium.launch({headless:true});
  let count = 0;
  try {
    for (const [size,[width,height]] of Object.entries(plan.viewports)) for (const scale of plan.scales) {
      if (![width,height].every(n => Number.isInteger(n) && n > 0 && n <= 8192) ||
          !Number.isFinite(scale) || scale < 0.5 || scale > 4 || width*height*scale*scale > 32000000) {
        throw Error("Invalid viewport or scale");
      }
      const context = await browser.newContext({viewport:{width,height}, deviceScaleFactor:scale,
        locale:plan.locale || "en-US", timezoneId:"UTC", reducedMotion:"reduce", serviceWorkers:"block",
        offline:true, acceptDownloads:false, colorScheme:plan.colorScheme || "light"});
      try {
        const errors = [];
        await installRoutes(context,root,errors);
        const page = await context.newPage();
        page.setDefaultTimeout(5000);
        page.on("pageerror", e => errors.push(e.message));
        page.on("popup", p => {errors.push("Popup"); void p.close();});
        page.on("dialog", d => {errors.push("Dialog"); void d.dismiss();});
        await page.goto(origin + "/" + encodeURIComponent(path.basename(input)));
        for (const state of plan.states) {
          const stem = label(size) + "-" + label(state.id) + "@" + scale;
          const base = path.join(output,stem);
          for (const action of state.actions) await perform(page,action);
          const snapshot = await measure(page,plan.selectors);
          if (state.focus && !snapshot.elements[state.focus]?.focused) throw Error(stem + " focus " + state.focus);
          for (const [key,expected] of Object.entries(state.text || {})) {
            if (snapshot.elements[key]?.text !== expected) throw Error(stem + " text " + key);
          }
          const png = await page.screenshot({animations:"disabled",caret:"hide",scale:"device"});
          if (errors.length) throw Error(stem + " " + errors.join(", "));
          const metadata = {engine:browser.version(), state:state.id, ...snapshot};
          fs.writeFileSync(base + ".json", JSON.stringify(metadata,null,2),{flag:"wx"});
          fs.writeFileSync(base + ".png",png,{flag:"wx"});
          count++;
        }
      } finally { await context.close(); }
    }
  } finally { await browser.close(); }
  console.log("Captured " + count + " client states");
}

module.exports = {capture};
if (require.main === module) {
  if (process.argv.length !== 5) throw Error("Usage: node capture_html.cjs index.html plan.json NEW_OUTPUT_DIRECTORY");
  capture(...process.argv.slice(2)).catch(error => { console.error(error.message); process.exitCode = 1; });
}
