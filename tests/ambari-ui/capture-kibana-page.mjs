// 通用 Kibana 页面截图：node capture-kibana-page.mjs <path> <shotName> [waitMs]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const KIBANA = 'http://192.0.2.12:5601';
let path = process.argv[2] || '/app/home';
if (!path.startsWith('/')) path = '/' + path;
const name = process.argv[3] || 'kibana-page';
const waitMs = Number(process.argv[4] || 45000);
const USER = process.env.KIBANA_USER || 'elastic';
const PASS = process.env.KIBANA_PASSWORD || 'CHANGE_ME';

async function loginIfNeeded() {
  const url = await evalJs('location.href');
  const hasLogin = await evalJs("!!(document.querySelector('input[data-test-subj=\"loginUsername\"]') || document.querySelector('input[name=\"username\"]'))");
  if (!/\/login/.test(String(url)) && !hasLogin) return false;
  const filled = await evalJs(`(() => {
    const u = document.querySelector('input[data-test-subj="loginUsername"]') || document.querySelector('input[name="username"]');
    const p = document.querySelector('input[data-test-subj="loginPassword"]') || document.querySelector('input[name="password"]');
    const b = document.querySelector('button[data-test-subj="loginSubmit"]') || document.querySelector('button[type="submit"]');
    if (!u || !p || !b) return false;
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
    setter.call(u, ${JSON.stringify(USER)}); u.dispatchEvent(new Event('input', { bubbles: true }));
    setter.call(p, ${JSON.stringify(PASS)}); p.dispatchEvent(new Event('input', { bubbles: true }));
    b.click();
    return true;
  })()`);
  console.log('login attempt:', filled);
  return filled;
}

const PROFILE = 'C:/Users/Administrator/AppData/Local/Temp/chrome-kibana-generic';
fs.rmSync(PROFILE, { recursive: true, force: true });
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=9258', '--user-data-dir=' + PROFILE, '--window-size=1600,1200', 'about:blank'], { stdio: 'ignore' });
const wait = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 40; i++) { try { await fetch('http://127.0.0.1:9258/json/version'); break; } catch { await wait(500); } }
const tab = await (await fetch('http://127.0.0.1:9258/json/new?about:blank', { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let seq = 0; const pending = new Map();
ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
const send = (method, params = {}) => { const id = ++seq; return new Promise(res => { pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); }); };
const evalJs = async expr => { const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.result?.exceptionDetails) return 'EXC: ' + r.result.exceptionDetails.exception?.description; return r.result?.result?.value; };
async function shot(n) {
  const s = await send('Page.captureScreenshot', { format: 'png' });
  if (s.result?.data) { fs.writeFileSync('test/screenshots/' + n + '.png', Buffer.from(s.result.data, 'base64')); console.log('shot:', n); }
}
await send('Page.enable'); await send('Runtime.enable');
const nav = await send('Page.navigate', { url: KIBANA + path });
console.log('nav result:', JSON.stringify(nav.result || nav.error || nav).slice(0, 300));
if (!nav.result || nav.error) {
  const nav2 = await send('Page.navigate', { url: KIBANA + path });
  console.log('nav2 result:', JSON.stringify(nav2.result || nav2.error || nav2).slice(0, 300));
}
await wait(Math.min(waitMs, 12000));
await loginIfNeeded();
await wait(15000);
if (/\/login/.test(String(await evalJs('location.href')))) await loginIfNeeded();
await wait(2000);
if (!String(await evalJs('location.href')).includes(path.split('?')[0])) {
  await send('Page.navigate', { url: KIBANA + path });
  await wait(waitMs);
}
console.log('url:', await evalJs('location.href'));
console.log('text:', (await evalJs('document.body.innerText') || '').slice(0, 1800));
await shot(name);
ws.close(); chrome.kill(); process.exit(0);
