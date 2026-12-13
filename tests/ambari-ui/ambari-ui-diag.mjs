import { spawn } from 'node:child_process';
import fs from 'node:fs';

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const AMBARI = 'http://192.0.2.11:8080';
const PROFILE = 'C:/Users/Administrator/AppData/Local/Temp/chrome-ambari-diag';

const basic = 'Basic ' + Buffer.from('admin:CHANGE_ME').toString('base64');
const login = await fetch(AMBARI + '/api/v1/login', { method: 'POST', headers: { Authorization: basic } });
const cookies = login.headers.getSetCookie();
const sessionCookie = cookies.map(c => c.split(';')[0]).find(c => c.toUpperCase().startsWith('AMBARISESSIONID'));
const [cName, cValue] = sessionCookie.split('=');

fs.rmSync(PROFILE, { recursive: true, force: true });
const chrome = spawn(CHROME, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--remote-debugging-port=9224', '--user-data-dir=' + PROFILE, '--window-size=1600,1200', 'about:blank'
], { stdio: 'ignore' });

async function wait(ms) { return new Promise(r => setTimeout(r, ms)); }
for (let i = 0; i < 40; i++) { try { await fetch('http://127.0.0.1:9224/json/version'); break; } catch { await wait(500); } }
const tab = await (await fetch('http://127.0.0.1:9224/json/new?about:blank', { method: 'PUT' })).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let seq = 0; const pending = new Map();
ws.onmessage = (ev) => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
function send(method, params = {}) { const id = ++seq; return new Promise(res => { pending.set(id, res); ws.send(JSON.stringify({ id, method, params })); }); }
async function evalJs(expression) {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (r.result?.exceptionDetails) return 'EXC: ' + JSON.stringify(r.result.exceptionDetails).slice(0, 500);
  return r.result?.result?.value;
}
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
await send('Network.setCookie', { name: cName, value: cValue, domain: '192.0.2.11', path: '/' });
await send('Page.navigate', { url: AMBARI + '/' });
await wait(45000);
console.log('services:', await evalJs('App.Service.find().mapBy("serviceName").join(",")'));
console.log('stack services:', await evalJs('App.StackService.find().mapBy("serviceName").join(",")'));
console.log('DORIS configTypes:', await evalJs('JSON.stringify(App.StackService.find("DORIS") ? App.StackService.find("DORIS").get("configTypes") : null)'));
console.log('transition:', await evalJs("App.router.transitionTo('main.services.service.configs', App.Service.find('DORIS')); 'ok'"));
await wait(25000);
console.log('--- TABS ---');
console.log(await evalJs('App.Tab.find().filter(t=>t.get("service_name")==="DORIS").map(t=>t.get("id")+"|"+t.get("name")+"|sections="+JSON.stringify(t.get("sections"))).join("\\n")'));
console.log('--- SECTIONS ---');
console.log(await evalJs('App.Section.find().filter(s=>String(s.get("id")).indexOf("DORIS")>=0).map(s=>s.get("id")+"|"+s.get("name")+"|subs="+JSON.stringify(s.get("sub_sections"))).join("\\n")'));
console.log('--- SUBSECTIONS ---');
console.log(await evalJs('App.SubSection.find().filter(s=>String(s.get("id")).indexOf("DORIS")>=0).map(s=>s.get("id")+"|loaded="+s.get("isLoaded")+"|props="+JSON.stringify(s.get("configProperties"))).join("\\n")'));
console.log('--- CONFIGS COLLECTION CHECK ---');
console.log(await evalJs('["http_port__fe","be_port__be","doris_home__doris-env","fe_heap_size__doris-env","webserver_port__be"].map(id=>id+"="+(App.configsCollection.getConfig(id)?"FOUND":"missing")).join(", ")'));
console.log('--- THEME DATA LOADED? ---');
console.log(await evalJs('App.router.get("mainServiceInfoConfigsController.selectedService") ? "controller ok" : "controller missing"'));
ws.close(); chrome.kill(); process.exit(0);
