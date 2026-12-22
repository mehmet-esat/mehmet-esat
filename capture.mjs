// Saves the CheckMyGit portfolio as portfolio-dark.png and portfolio-light.png.
//   node capture.mjs            (needs Node 22 or later and Google Chrome)
//   CHROME=<path> node capture.mjs
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const URL = 'https://checkmygit.com/mehmet-esat?template=github';
const WIDTH = 1180;
const chrome = process.env.CHROME ?? ['C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome'].find(existsSync);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const profile = mkdtempSync(join(tmpdir(), 'portfolio-'));
const browser = spawn(chrome, ['--headless=new', '--remote-debugging-port=9377', `--user-data-dir=${profile}`, '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
try {
  let page;
  for (let i = 0; i < 60 && !page; i++) {
    await sleep(250);
    page = await fetch('http://127.0.0.1:9377/json').then((r) => r.json()).then((l) => l.find((t) => t.type === 'page')).catch(() => null);
  }
  const socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((r) => (socket.onopen = r));
  let id = 0;
  const waiting = new Map();
  socket.onmessage = (e) => { const m = JSON.parse(e.data); waiting.get(m.id)?.(m); };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    waiting.set(++id, (m) => (m.error ? reject(new Error(m.error.message)) : resolve(m.result)));
    socket.send(JSON.stringify({ id, method, params }));
  });
  const run = async (expression) => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result.value;

  for (const theme of ['dark', 'light']) {
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: theme }, { name: 'prefers-reduced-motion', value: 'reduce' }] });
    await send('Emulation.setDeviceMetricsOverride', { width: WIDTH, height: 1400, deviceScaleFactor: 2, mobile: false });
    await send('Page.navigate', { url: URL });
    // The profile is streamed in after the page shell.
    let ready = false;
    for (let i = 0; i < 80 && !ready; i++) {
      await sleep(500);
      ready = await run(`document.body.innerText.includes('Notable Projects') && [...document.images].every((i) => i.complete)`);
    }
    if (!ready) throw new Error('The portfolio did not load.');
    await sleep(2500);
    // Only the portfolio itself, without the site's toolbar and footer.
    const clip = await run(`(() => {
      document.querySelector('header').style.display = 'none';
      const r = document.querySelector('main > div').getBoundingClientRect();
      return { x: r.x, y: r.y, width: r.width, height: r.height, scale: 1 };
    })()`);
    const { data } = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip });
    writeFileSync(`portfolio-${theme}.png`, Buffer.from(data, 'base64'));
  }
  await send('Browser.close').catch(() => {});
} finally {
  browser.kill();
  await sleep(500);
  try { rmSync(profile, { recursive: true, force: true }); } catch { /* Chrome may still hold a file */ }
}
