// Playwright drives a private browser at a synthetic origin. No user profile or real server.
'use strict';
const {chromium} = require('playwright');
const {AxeBuilder} = require('@axe-core/playwright');
const {expect} = require('@playwright/test');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const spec = JSON.parse(fs.readFileSync(0, 'utf8'));
const home = 'https://audit.invalid/';
const files = new Set([spec.target, ...spec.include || []]);
const entry = new URL(spec.target.split('/').map(encodeURIComponent).join('/'), home).href;
const result = {
  total:0, failed:0, errors:0, skipped:0, controls:0, pages:0, transitions:0,
  external:0, unavailable:0, overflow:0, obscured:0, browserErrors:0,
  violations:[], failures:[], loadMs:0
};
function check(ok, code) {
  result.total++;
  if (!ok) {result.failed++; result.failures.push(code);}
}
const layout = async page => {
  const state = await page.evaluate(() => {
    const controls = Array.from(document.querySelectorAll(
      'a[href],button,select,input:not([type=hidden]),textarea,[role=button],[role=link]'));
    let obscured=0;
    for (const el of controls) {
      const r=el.getBoundingClientRect();
      const x=r.x+r.width/2, y=r.y+r.height/2;
      if (!r.width || !r.height || x<0 || x>=innerWidth || y<0 || y>=innerHeight) continue;
      if (getComputedStyle(el).visibility!=='visible' || el.matches(':disabled')) continue;
      const top=document.elementFromPoint(x,y);
      if (top && !el.contains(top) && !top.contains(el)) obscured++;
    }
    return {overflow:document.documentElement.scrollWidth>innerWidth+1, controls:controls.length,
            obscured, broken:[...document.images].filter(el=>el.complete && !el.naturalWidth).length};
  });
  result.controls+=state.controls;
  result.pages++;
  result.overflow+=Number(state.overflow);
  result.obscured+=state.obscured;
  check(!state.overflow,'horizontal-overflow');
  check(!state.obscured,'covered-control');
  check(!state.broken,'broken-image');
};

const online = new WeakMap();
async function newPage(browser, storageState, initial = false, url = entry) {
  const ctx=await browser.newContext({
    viewport:{width:spec.viewport[0],height:spec.viewport[1]},
    storageState, serviceWorkers:'block',offline:true,acceptDownloads:false,permissions:[],
    timezoneId:'UTC',locale:'en-US',reducedMotion:'reduce'
  });
  online.set(ctx, true);
  const responses = (spec.responses || []).slice();
  await ctx.route('**/*', async route=>{
    const request=route.request();
    const url=new URL(request.url());
    if (url.origin!==new URL(home).origin) {
      result.external++; return route.abort();
    }
    const at=responses.findIndex(r=>r.method===request.method() && r.path===url.pathname);
    if (at>=0) {
      if (!online.get(ctx)) {
        result.disconnected=(result.disconnected||0)+1;
        return route.abort('internetdisconnected');
      }
      const answer=responses.splice(at,1)[0];
      result.mocked=(result.mocked||0)+1;
      return route.fulfill({status:answer.status, json:answer.json});
    }
    if (request.method()!=='GET') {
      result.external++; return route.abort();
    }
    let key;
    try { key=decodeURIComponent(url.pathname.slice(1)); } catch { return route.abort(); }
    if (!key || key.endsWith('/')) key+='index.html';
    if (!files.has(key)) {
      if (key!=='favicon.ico') result.unavailable++;
      return route.fulfill({status:404,body:''});
    }
    return route.fulfill({path:path.join(process.cwd(),key),headers:{
      'Content-Security-Policy':"default-src 'self' data: blob:; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; object-src 'none'; form-action 'self'; base-uri 'self'; frame-src 'self'"
    }});
  });
  await ctx.routeWebSocket(/.*/,socket=>{result.external++;return socket.close();});
  const page=await ctx.newPage();
  page.setDefaultTimeout(spec.waitMs || 3500);
  page.on('pageerror',()=>result.browserErrors++);
  page.on('dialog',d=>d.dismiss().catch(()=>{}));
  page.on('popup',p=>p.close().catch(()=>{}));
  const start=Date.now();
  const response=await page.goto(url,{waitUntil:'load'});
  if (!response || !response.ok()) throw Error('Entry unavailable');
  await page.evaluate(()=>document.fonts.ready.then(()=>true));
  if (initial) result.loadMs=Date.now()-start;
  return page;
}

async function step(page, op, number) {
  if (['disconnect','reconnect'].includes(op.action)) {
    online.set(page.context(),op.action==='reconnect');
    return;
  }
  if (op.action==='reload') {
    await page.reload({waitUntil:'load'});
    return;
  }
  if (op.action==='back') {
    await page.goBack();
    return;
  }
  if (op.action==='route') {
    await expect(page).toHaveURL(new URL(op.value,home).href,{timeout:spec.waitMs||3500});
    result.total++;
    return;
  }
  if (op.action==='layout') return layout(page);
  const target=page.locator(op.selector);
  const opts={timeout:spec.waitMs||3500};
  switch (op.action) {
    case 'click': return target.click();
    case 'fill': return target.fill(op.value);
    case 'press': return target.press(op.value);
    case 'check': return target.setChecked(op.value);
    case 'select': return target.selectOption(op.value);
    case 'text': await expect(target).toHaveText(op.value,opts);break;
    case 'value': await expect(target).toHaveValue(op.value,opts);break;
    case 'visible': await expect(target).toBeVisible(opts);break;
    case 'hidden': await expect(target).toBeHidden(opts);break;
    case 'disabled': await expect(target).toBeDisabled(opts);break;
    case 'enabled': await expect(target).toBeEnabled(opts);break;
    case 'count': await expect(target).toHaveCount(op.value,opts);break;
    default: throw Error('Unsupported action at '+number);
  }
  result.total++;
}

async function main(){
  const browser=await chromium.launch({
    executablePath:process.env.CHROME_PATH,headless:true,chromiumSandbox:true,
    args:['--disable-background-networking','--disable-component-update','--disable-sync',
          '--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND']
  });
  try {
    let page=await newPage(browser,undefined,true);
    await layout(page);
    if (spec.axe!==false) {
      const report=await new AxeBuilder({page}).analyze();
      result.violations=report.violations.map(item=>item.id);
      check(!report.violations.some(v=>['critical','serious'].includes(v.impact)),'axe-serious');
    }
    if (spec.explore) {
      // One isolated test per visible action. Never click through a shared account or real origin.
      const selector='a[href],button:not([disabled]),[role=button],input[type=submit]';
      const count=await page.locator(selector).count();
      for(let i=0;i<count;i++){
        const probe=await newPage(browser);
        try{
          const item=probe.locator(selector).nth(i);
          if(!(await item.isVisible()) || !(await item.isEnabled())) {result.skipped++;continue;}
          const before=probe.url();
          await item.click();
          result.total++;
          if(probe.url()!==before) result.transitions++;
          if (probe.url().startsWith(home)) await layout(probe);
          else check(false,'unexpected-navigation');
        }catch{check(false,'click-'+(i+1));}
        finally {await probe.context().close();}
      }
    }
    let i=0;
    for (const op of spec.steps||[]){
      i++;
      try{
        if (op.action==='restart') {
          const state=await page.context().storageState({indexedDB:true});
          await page.context().close();
          page=await newPage(browser,state);
          await layout(page);
        } else {
          await step(page,op,i);
        }
      }
      catch{check(false,'step-'+i+'-'+op.action);result.skipped+=spec.steps.length-i;break;}
    }
    if (spec.steps?.length) await layout(page);
    if (spec.visual || spec.expectedImage || spec.compare) {
      const png=await page.screenshot({animations:'disabled',caret:'hide',scale:'css',fullPage:true});
      result.image=crypto.createHash('sha256').update(png).digest('hex');
      if(spec.expectedImage) check(result.image===spec.expectedImage,'image-changed');
      if (spec.compare) {
        const pixelmatch=require('pixelmatch').default;
        const {PNG}=require('pngjs');
        const ref=new URL(spec.compare.reference.split('/').map(encodeURIComponent).join('/'),home);
        const expected=await newPage(browser,undefined,false,ref.href);
        try {
          const other=await expected.screenshot({animations:'disabled',caret:'hide',scale:'css',fullPage:true});
          const a=PNG.sync.read(png);
          const b=PNG.sync.read(other);
          result.reference=crypto.createHash('sha256').update(other).digest('hex');
          check(a.width===b.width && a.height===b.height,'reference-size');
          if(a.width===b.width && a.height===b.height) {
            result.changedPixels=pixelmatch(a.data,b.data,null,a.width,a.height,{threshold:spec.compare.threshold});
            result.totalPixels=a.width*a.height;
            check(result.changedPixels<=spec.compare.maxPixels,'visual-difference');
          }
        } finally {await expected.context().close();}
      }
    }
    if(spec.maxLoadMs) check(result.loadMs<=spec.maxLoadMs,'load-budget');
    check(result.browserErrors===0,'page-error');
    if(result.external || result.unavailable)result.skipped++;
  }finally{await browser.close();}
  process.stdout.write(JSON.stringify(result));
}
main().catch(()=>{process.exitCode=2;});
