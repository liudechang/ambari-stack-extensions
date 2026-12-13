// 验证 ROCKETMQ 配置页是否渲染 Dashboard 相关属性（SETTINGS 分区）
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const AMBARI = 'http://192.0.2.11:8080';
const PROFILE = 'C:/Users/Administrator/AppData/Local/Temp/chrome-rmq-configs';
const basic = 'Basic ' + Buffer.from('admin:CHANGE_ME').toString('base64');
const login = await fetch(AMBARI + '/api/v1/login', { method: 'POST', headers: { Authorization: basic } });
const sessionCookie = login.headers.getSetCookie().map(c => c.split(';')[0]).find(c => c.toUpperCase().startsWith('AMBARISESSIONID'));
const [cName, cValue] = sessionCookie.split('=');
fs.rmSync(PROFILE, { recursive: true, force: true });
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=9243', '--user-data-dir=' + PROFILE, '--window-size=1600,1500', 'about:blank'], { stdio: 'ignore' });
const wait = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 40; i++) { try { await fetch('http://127.0.0.1:9243/json/version'); break; } catch { await wait(500); } }
const tab = await (await fetch('http://127.0.0.1:9243/json/new?about:blank', { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let seq = 0; const pending = new Map();
ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
const send = (method, params = {}) => { const id = ++seq; return new Promise(res => { pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); }); };
const evalJs = async expr => { const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true }); if (r.result?.exceptionDetails) return 'EXC: ' + r.result.exceptionDetails.exception?.description; return r.result?.result?.value; };
await send('Page.enable'); await send('Runtime.enable');
await send('Network.setCookie', { name: cName, value: cValue, domain: '192.0.2.11', path: '/' });
await send('Page.navigate', { url: AMBARI + '/' });
await wait(40000);
await evalJs("App.router.transitionTo('main.services.service.configs', App.Service.find('ROCKETMQ')); 'ok'");
await wait(22000);
const text = await evalJs('document.body.innerText') || '';
for (const k of ['Dashboard 端口', '启用 Dashboard', 'Dashboard 目录', 'Dashboard 堆大小']) {
  console.log(k + ':', text.includes(k));
}
const s = await send('Page.captureScreenshot', { format: 'png' });
if (s.result?.data) fs.writeFileSync('test/screenshots/rocketmq-configs-dashboard.png', Buffer.from(s.result.data, 'base64'));
ws.close(); chrome.kill(); process.exit(0);
