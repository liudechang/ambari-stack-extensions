// 验证 KIBANA / LOGSTASH 摘要服务指标、指标页、热力图页
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const AMBARI = 'http://192.0.2.11:8080';
const PROFILE = 'C:/Users/Administrator/AppData/Local/Temp/chrome-kibana-logstash';
const basic = 'Basic ' + Buffer.from('admin:CHANGE_ME').toString('base64');
const login = await fetch(AMBARI + '/api/v1/login', { method: 'POST', headers: { Authorization: basic } });
const sessionCookie = login.headers.getSetCookie().map(c => c.split(';')[0]).find(c => c.toUpperCase().startsWith('AMBARISESSIONID'));
const [cName, cValue] = sessionCookie.split('=');
fs.rmSync(PROFILE, { recursive: true, force: true });
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=9248', '--user-data-dir=' + PROFILE, '--window-size=1600,1500', 'about:blank'], { stdio: 'ignore' });
const wait = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 40; i++) { try { await fetch('http://127.0.0.1:9248/json/version'); break; } catch { await wait(500); } }
const tab = await (await fetch('http://127.0.0.1:9248/json/new?about:blank', { method: 'PUT' })).json();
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
await send('Network.setCookie', { name: cName, value: cValue, domain: '192.0.2.11', path: '/' });
await send('Page.navigate', { url: AMBARI + '/' });
await wait(45000);
async function go(service, route, name, waitMs) {
  await evalJs("App.router.transitionTo('" + route + "', App.Service.find('" + service + "')); 'ok'");
  await wait(waitMs);
  const text = await evalJs('document.body.innerText') || '';
  console.log('=== ' + name + ' ===');
  console.log(text.slice(0, 1200));
  await shot(name);
}
await go('KIBANA', 'main.services.service.summary', 'kibana-summary-kpi', 50000);
await go('KIBANA', 'main.services.service.metrics', 'kibana-metrics', 50000);
await go('KIBANA', 'main.services.service.heatmaps', 'kibana-heatmaps', 50000);
await go('LOGSTASH', 'main.services.service.summary', 'logstash-summary-kpi', 50000);
await go('LOGSTASH', 'main.services.service.metrics', 'logstash-metrics', 50000);
await go('LOGSTASH', 'main.services.service.heatmaps', 'logstash-heatmaps', 50000);
const tabs = await evalJs("Array.from(document.querySelectorAll('.nav-tabs a, .service-tabs a')).map(a => (a.textContent||'').trim()).filter(Boolean).join(' | ')");
console.log('=== tabs ===');
console.log(tabs);
ws.close(); chrome.kill(); process.exit(0);
