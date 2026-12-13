import fs from 'node:fs';
const p = 'E:/vm/ambari/stacks/DORIS/widgets.json';
const d = JSON.parse(fs.readFileSync(p, 'utf8'));
const map = {
  '${mem_total}': '${mem_total/1048576}',
  '${mem_free}': '${mem_free/1048576}',
  '${disk_total}': '${disk_total/1048576}',
  '${disk_free}': '${disk_free/1048576}',
  '${bytes_in}': '${bytes_in/1024}',
  '${bytes_out}': '${bytes_out/1024}'
};
let n = 0;
for (const layout of d.layouts) {
  for (const w of layout.widgetLayoutInfo) {
    for (const v of (w.values || [])) {
      if (map[v.value]) { v.value = map[v.value]; n++; }
    }
  }
}
fs.writeFileSync(p, JSON.stringify(d, null, 2));
console.log('updated', n, 'values');
