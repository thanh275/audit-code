const { chromium } = require('playwright');
const { AxeBuilder } = require('@axe-core/playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({
    args: ['--disable-background-networking', '--host-resolver-rules=MAP * ~NOTFOUND'],
    executablePath: process.env.CHROME_PATH, chromiumSandbox: true, headless: true,
  });
  try {
    const context = await browser.newContext({offline: true, serviceWorkers: 'block'});
    const page = await context.newPage();
    if (process.argv[2]) {
      const { pathToFileURL } = require("node:url");
      const { existsSync } = require("node:fs");
      const { dirname, join } = require("node:path");
      const report = process.argv[2];
      for (const width of [320, 375, 1350]) {
        await page.setViewportSize({width, height: 905});
        await page.goto(pathToFileURL(report).href);
        await page.locator("summary").first().click();
        const links = await page.evaluate(() => ({
          width: document.body.scrollWidth,
          hashes: Array.from(document.links).filter(a => a.hash && !document.getElementById(a.hash.slice(1))).length,
          tables: Array.from(document.links, a => a.getAttribute('href')).filter(h => h.endsWith('.csv')),
        }));
        assert.equal(links.width, width);
        assert.equal(links.hashes, 0);
        assert.equal(new Set(links.tables).size, 20);
        assert(links.tables.every(h => existsSync(join(dirname(report), h))));
        const checked = await new AxeBuilder({page}).analyze();
        assert(checked.passes.length > 0);
        assert.deepEqual(checked.violations.map(v => v.id), []);
      }
      console.log('Offline report, table links and three viewport checks OK');
      return;
    }
    await page.setContent('<!doctype html><html lang="en"><title>Offline</title><main><button onclick="this.textContent=42">Run</button></main></html>');
    await page.getByRole('button', {name: 'Run'}).click();
    assert.equal(await page.locator('button').textContent(), '42');
    const result = await new AxeBuilder({page}).analyze();
    assert(result.passes.length > 0);
    console.log('Offline Chromium click and axe-core OK');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
