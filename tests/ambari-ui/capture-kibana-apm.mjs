// 截取 Kibana Observability / APM 页面
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const KIBANA = 'http://192.0.2.12:5601';
const PROFILE = 'C:/Users/Administrator/AppData/Local/Temp/chrome-kibana-apm';
fs.rmSync(PROFILE, { recursive: true, force: true });
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=9252', '--user-data-dir=' + PROFILE, '--window-size=1600,1200', 'about:blank'], { stdio: 'ignore' });
const wait = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 40; i++) { try { await fetch('http://127.0.0.1:9252/json/version'); break; } catch { await wait(500); } }
const tab = await (await fetch('http://127.0.0.1:9252/json/new?about:blank', { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let seq = 0; const pending = new Map();
ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
const send = (method, params = {}) => { const id = ++seq; return new Promise(res => { pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); }); };
const evalJs = async expr => { const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.result?.exceptionDetails) return 'EXC: ' + r.result.exceptionDetails.exception?.description; return r.result?.result?.value; };
async function shot(name) {
  const s = await send('Page.captureScreenshot', { format: 'png' });
  if (s.result?.data) { fs.writeFileSync('test/screenshots/' + name + '.png', Buffer.from(s.result.data, 'base64')); console.log('shot:', name); }
}
await send('Page.enable'); await send('Runtime.enable');
await send('Page.navigate', { url: KIBANA + '/app/apm' });
await wait(45000);
console.log('url:', await evalJs('location.href'));
console.log('text:', (await evalJs('document.body.innerText') || '').slice(0, 1000));
await shot('kibana-apm-observability');
await send('Page.navigate', { url: KIBANA + '/app/observability' });
await wait(30000);
console.log('obs url:', await evalJs('location.href'));
await shot('kibana-observability');
ws.close(); chrome.kill(); process.exit(0);
