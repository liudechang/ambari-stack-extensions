import { spawn } from 'node:child_process';
import fs from 'node:fs';

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const AMBARI = 'http://192.0.2.11:8080';
const PROFILE = 'C:/Users/Administrator/AppData/Local/Temp/chrome-ambari-ui';
const OUT = 'test/screenshots/ambari-doris-configs.png';

// 1. login to get session cookie
const basic = 'Basic ' + Buffer.from('admin:CHANGE_ME').toString('base64');
const login = await fetch(AMBARI + '/api/v1/login', { method: 'POST', headers: { Authorization: basic } });
console.log('login status:', login.status);
let cookies = [];
try { cookies = login.headers.getSetCookie(); } catch { cookies = []; }
console.log('set-cookie count:', cookies.length);
const sessionCookie = cookies.map(c => c.split(';')[0]).find(c => c.toUpperCase().startsWith('AMBARISESSIONID'));
if (!sessionCookie) { console.log('NO SESSION COOKIE', cookies); process.exit(1); }
const [cName, cValue] = sessionCookie.split('=');
console.log('cookie name:', cName);

// 2. clean profile, start chrome
fs.rmSync(PROFILE, { recursive: true, force: true });
const chrome = spawn(CHROME, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--remote-debugging-port=9222', '--user-data-dir=' + PROFILE, '--window-size=1600,1200',
  'about:blank'
], { stdio: 'ignore' });

async function wait(ms) { return new Promise(r => setTimeout(r, ms)); }
let version;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch('http://127.0.0.1:9222/json/version')).json(); break; } catch { await wait(500); }
}
if (!version) { console.log('CHROME NOT STARTED'); chrome.kill(); process.exit(1); }
console.log('chrome:', version.Browser);

// 3. new tab via CDP
const tab = await (await fetch('http://127.0.0.1:9222/json/new?about:blank', { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let seq = 0;
const pending = new Map();
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
};
function send(method, params = {}) {
  const id = ++seq;
  return new Promise(res => { pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
}
await send('Page.enable');
await send('Runtime.enable');
await send('Network.enable');
await send('Network.setCookie', { name: cName, value: cValue, domain: '192.0.2.11', path: '/' });
await send('Page.navigate', { url: AMBARI + '/#/main/services/DORIS/configs' });

// 4. wait for Ember app, then force hash navigation (initial load may redirect to dashboard)
await wait(15000);
let hashRes = await send('Runtime.evaluate', { expression: 'window.location.hash', returnByValue: true });
console.log('hash after first load:', hashRes.result?.result?.value);
await send('Runtime.evaluate', { expression: "window.location.hash = '#/main/services/DORIS/configs'; 'set'" });
await wait(25000);
hashRes = await send('Runtime.evaluate', { expression: 'window.location.hash', returnByValue: true });
console.log('hash now:', hashRes.result?.result?.value);
const evalRes = await send('Runtime.evaluate', { expression: 'document.body.innerText', returnByValue: true });
const text = evalRes.result?.result?.value || '';
console.log('===== BODY TEXT (first 3000) =====');
console.log(text.slice(0, 3000));
const shot = await send('Page.captureScreenshot', { format: 'png' });
if (shot.result?.data) {
  fs.writeFileSync(OUT, Buffer.from(shot.result.data, 'base64'));
  console.log('screenshot saved:', OUT);
}
ws.close();
chrome.kill();
process.exit(0);
