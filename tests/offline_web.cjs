const { chromium } = require('playwright');
const { AxeBuilder } = require('@axe-core/playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH, chromiumSandbox: true, headless: true,
  });
  try {
    const context = await browser.newContext({offline: true, serviceWorkers: 'block'});
    const page = await context.newPage();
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
