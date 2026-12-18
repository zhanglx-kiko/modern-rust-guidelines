import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { chromium } from 'playwright';
import { base, builtFiles, dist, keywords, resolveFile } from './pages.mjs';

const files = builtFiles();
const types = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8',
  '.woff2': 'font/woff2', '.json': 'application/json', '.svg': 'image/svg+xml' };
const server = http.createServer((req, res) => {
  let file;
  try { file = resolveFile(files, new URL(req.url, 'http://localhost').pathname); }
  catch { res.writeHead(400).end(); return; }
  if (!file) { res.writeHead(404).end(); return; }
  res.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(path.join(dist, file)).pipe(res);
});
const errors = [];
let browser;
const record = { pid: process.pid, parentPid: process.ppid, childPids: [], ports: [],
  startedAt: new Date().toISOString(), workingDirectory: process.cwd(), commandLine: 'node scripts/browser.mjs',
  startedBy: 'docs:browser', reason: 'check production HTML in Chromium', cleanupHint: 'finally close browser and server' };
function log(state) {
  if (process.env.P5_LEDGER) fs.appendFileSync(process.env.P5_LEDGER, JSON.stringify({ ...record, state }) + '\n');
}
async function pageFor(options) {
  const page = await browser.newPage(options);
  page.setDefaultTimeout(7000);
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', e => { if (e.type() === 'error') errors.push(e.text()); });
  page.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  return page;
}
async function search(page, query, sequential, enter = false) {
  const input = page.locator('#localsearch-input');
  await page.locator('.VPNavBarSearch button:visible').first().click();
  await input.waitFor();
  assert.equal(await input.inputValue(), '');
  if (sequential && query.startsWith('RS-')) {
    const prefix = query.slice(0, -2);
    await input.pressSequentially(prefix, { delay: 115 });
    await page.locator(`.VPLocalSearchBox a.result[href*="#${prefix.toLowerCase()}"]`).first().waitFor();
    await input.pressSequentially(query.slice(-2), { delay: 115 });
  } else if (sequential) {
    await input.pressSequentially(query, { delay: 115 });
  } else {
    await input.fill(query);
  }
  const id = query.toLowerCase();
  const results = page.locator('.VPLocalSearchBox a.result');
  let result = results.first();
  if (query.startsWith('RS-')) {
    await page.waitForFunction(id => document.querySelector('.VPLocalSearchBox a.result')?.hash === '#' + id, id);
  } else {
    result = results.and(page.locator(keywords[query].split('|').map(d => `a[href*="#rs-${d}-"]`).join(','))).first();
  }
  await result.waitFor();
  const href = await result.getAttribute('href');
  const title = (await result.locator('.titles').innerText()).replace(/\s+/g, ' ');
  console.log(`${sequential ? 'keys' : 'fill'} ${query} -> ${href} ${title}`);
  assert.ok(href.startsWith(base) && title);
  if (enter) await input.press('Enter');
  else await result.click();
  await page.waitForURL(url => url.pathname + url.hash === href);
  await page.locator(new URL(href, page.url()).hash).waitFor();
  await input.waitFor({ state: 'hidden' });
  assert.deepEqual(errors, []);
}
async function language(page, text, dest) {
  const menu = page.locator('.VPNavBarTranslations');
  await menu.hover();
  await menu.getByRole('link', { name: text }).click();
  await page.waitForURL(url => url.pathname + url.hash === base + dest);
  await page.locator(new URL(page.url()).hash).waitFor();
  console.log(`Language: ${dest}`);
}
try {
  await new Promise((ok, fail) => server.once('error', fail).listen(0, '127.0.0.1', ok));
  const port = server.address().port;
  record.ports.push(port);
  log('listening');
  const home = `http://127.0.0.1:${port}${base}`;
  browser = await chromium.launch({ channel: 'chromium', headless: true });
  const session = await browser.newBrowserCDPSession();
  record.childPids = (await session.send('SystemInfo.getProcessInfo')).processInfo.map(p => p.id);
  log('running');
  console.log(`Chromium ${browser.version()} production ${base}`);
  const desktop = await pageFor({ viewport: { width: 1500, height: 900 } });
  await desktop.goto(home);
  await desktop.locator('.VPNavBarSearch button:visible').first().click();
  const input = desktop.locator('#localsearch-input');
  await input.fill('生命');
  await desktop.locator('.result').first().waitFor();
  await input.fill('');
  await desktop.locator('.result').first().waitFor({ state: 'detached' });
  await input.fill('zzzzzzzz404nomatches');
  await desktop.locator('.no-results').waitFor();
  assert.equal(await desktop.locator('.VPLocalSearchBox a.result').count(), 0);
  await input.press('Escape');
  await search(desktop, 'RS-ERR-001', true, true);
  const chapter = desktop.url().split(home)[1];
  await language(desktop, 'English', 'en/rule-reference#rs-err-001');
  await desktop.reload();
  await language(desktop, '简体中文', chapter);
  await desktop.goto(home + 'en/');
  await search(desktop, 'RS-API-001', false);
  const back = await desktop.locator('#rs-api-001').evaluate(el => el.id);
  await desktop.locator('.VPNavBarTranslations').hover();
  await desktop.locator('.VPNavBarTranslations').getByRole('link', { name: '简体中文' }).click();
  await desktop.waitForURL(url => url.pathname.startsWith(base + 'guide/chapter-') && url.hash === '#' + back);
  await desktop.reload();
  await desktop.locator('#rs-api-001').waitFor();
  for (const q of ['RS-OWN-005', 'RS-CON-002', 'RS-ASYNC-005', 'RS-FFI-003', 'RS-AGT-001', ...Object.keys(keywords)]) {
    await search(desktop, q, ['RS-ASYNC-005', 'Mutex', '生命周期'].includes(q));
  }
  const mobile = await pageFor({ viewport: { width: 390, height: 844 }, isMobile: true, colorScheme: 'dark' });
  await mobile.goto(home);
  await mobile.locator('html.dark').waitFor();
  await search(mobile, '取消安全', false);
  await mobile.goto(home + 'en/');
  await search(mobile, 'PatchField', true);
  assert.deepEqual(errors, []);
  console.log('[PASS] Search, clear, no hits, navigation, locales, deep links, dark mobile. No page/console/HTTP errors.');
} finally {
  if (errors.length) console.error(errors);
  try { await browser?.close(); }
  finally {
    server.closeAllConnections();
    await new Promise(resolve => server.close(resolve));
    log('closed');
  }
}
