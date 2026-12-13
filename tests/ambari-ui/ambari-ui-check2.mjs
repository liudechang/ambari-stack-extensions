import { spawn } from 'node:child_process';
import fs from 'node:fs';

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const AMBARI = 'http://192.0.2.11:8080';
const PROFILE = 'C:/Users/Administrator/AppData/Local/Temp/chrome-ambari-ui2';
const OUT = 'test/screenshots/ambari-doris-configs2.png';

const basic = 'Basic ' + Buffer.from('admin:CHANGE_ME').toString('base64');
const login = await fetch(AMBARI + '/api/v1/login', { method: 'POST', headers: { Authorization: basic } });
console.log('login status:', login.status);
const cookies = login.headers.getSetCookie();
const sessionCookie = cookies.map(c => c.split(';')[0]).find(c => c.toUpperCase().startsWith('AMBARISESSIONID'));
const [cName, cValue] = sessionCookie.split('=');

fs.rmSync(PROFILE, { recursive: true, force: true });
const chrome = spawn(CHROME, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--remote-debugging-port=9223', '--user-data-dir=' + PROFILE, '--window-size=1600,1200',
  'about:blank'
], { stdio: 'ignore' });

async function wait(ms) { return new Promise(r => setTimeout(r, ms)); }
let version;
for (let i = 0; i < 40; i++) {
  try { version = await (await fetch('http://127.0.0.1:9223/json/version')).json(); break; } catch { await wait(500); }
}
const tab = await (await fetch('http://127.0.0.1:9223/json/new?about:blank', { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let seq = 0;
const pending = new Map();
const badResponses = [];
const consoleErrors = [];
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
  if (msg.method === 'Network.responseReceived') {
    const r = msg.params.response;
    if (r.status >= 400) badResponses.push(r.status + ' ' + r.url);
  }
  if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') {
    consoleErrors.push((msg.params.args || []).map(a => a.value || a.description || '').join(' ').slice(0, 300));
  }
};
function send(method, params = {}) {
  const id = ++seq;
  return new Promise(res => { pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); });
}
async function evalJs(expression) {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  return r.result?.result?.value;
}
await send('Page.enable');
await send('Runtime.enable');
await send('Network.enable');
await send('Network.setCookie', { name: cName, value: cValue, domain: '192.0.2.11', path: '/' });
await send('Page.navigate', { url: AMBARI + '/' });

// wait for Ember app
let ready = false;
for (let i = 0; i < 60; i++) {
  await wait(1000);
  const v = await evalJs("typeof App !== 'undefined' && !!App.router && App.Service && App.Service.find().length > 0");
  if (v) { ready = true; console.log('Ember app ready after', i + 1, 's; services:', await evalJs('App.Service.find().mapBy("serviceName").join(",")')); break; }
}
if (!ready) console.log('EMBER NOT READY');

// direct transition to DORIS configs via Ember router
console.log('transition result:', await evalJs("App.router.transitionTo('main.services.service.configs', App.Service.find('DORIS')); 'ok'"));
await wait(20000);
console.log('hash:', await evalJs('window.location.hash'));
const text = await evalJs('document.body.innerText') || '';
console.log('===== BODY TEXT (first 4000) =====');
console.log(text.slice(0, 4000));
const shot = await send('Page.captureScreenshot', { format: 'png' });
if (shot.result?.data) { fs.writeFileSync(OUT, Buffer.from(shot.result.data, 'base64')); console.log('screenshot saved:', OUT); }
console.log('===== BAD RESPONSES =====');
console.log(badResponses.slice(0, 30).join('\n'));
console.log('===== CONSOLE ERRORS =====');
console.log(consoleErrors.slice(0, 20).join('\n---\n'));
ws.close();
chrome.kill();
process.exit(0);
