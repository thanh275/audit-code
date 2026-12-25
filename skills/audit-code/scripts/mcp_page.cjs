// Trusted MCP page hook for a single isolated, local HTML fixture.
// Paths come from the staged file list, never from scripts or links in the page.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(process.cwd(), 'fixture');
const files = new Set(JSON.parse(fs.readFileSync(path.join(process.cwd(), 'paths.json'), 'utf8')));
exports.default = async ({page}) => {
  const context = page.context();
  await context.setOffline(true);
  await context.routeWebSocket(/.*/, socket => socket.close());
  await context.route('**/*', async route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== 'https://audit.invalid' || request.method() !== 'GET') return route.abort();
    let key;
    try {
      key = decodeURIComponent(url.pathname.slice(1));
    } catch {
      return route.abort();
    }
    if (!files.has(key)) return route.fulfill({status: 404, body: ''});
    await route.fulfill({
      path: path.join(root, key),
      headers: {
        'Content-Security-Policy': "default-src 'self' data: blob:; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'self'; form-action 'none'; frame-src 'self'; connect-src 'none'"
      }
    });
  });
};
