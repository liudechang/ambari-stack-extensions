import fs from 'node:fs';
const p = 'E:/vm/ambari/stacks/DORIS/widgets.json';
const d = JSON.parse(fs.readFileSync(p, 'utf8'));
const hm = {
  layout_name: 'default_doris_heatmap',
  display_name: 'Standard Doris Heatmap',
  section_name: 'DORIS_HEATMAPS',
  widgetLayoutInfo: [
    { widget_name: 'Doris FE CPU User', default_section_name: 'DORIS_HEATMAPS', description: 'CPU user usage of the Doris FE host.', widget_type: 'HEATMAP', is_visible: true,
      metrics: [{ name: 'cpu_user', metric_path: 'metrics/cpu/cpu_user', service_name: 'DORIS', component_name: 'DORIS_FE' }],
      values: [{ name: 'Doris FE CPU User', value: '${cpu_user}' }], properties: { display_unit: '%', max_limit: '100' } },
    { widget_name: 'Doris FE Memory Free', default_section_name: 'DORIS_HEATMAPS', description: 'Free memory of the Doris FE host.', widget_type: 'HEATMAP', is_visible: true,
      metrics: [{ name: 'mem_free', metric_path: 'metrics/memory/mem_free', service_name: 'DORIS', component_name: 'DORIS_FE' }],
      values: [{ name: 'Doris FE Memory Free', value: '${mem_free}' }], properties: { display_unit: 'GB', max_limit: '32' } },
    { widget_name: 'Doris BE CPU User', default_section_name: 'DORIS_HEATMAPS', description: 'CPU user usage of the Doris BE host.', widget_type: 'HEATMAP', is_visible: true,
      metrics: [{ name: 'cpu_user', metric_path: 'metrics/cpu/cpu_user', service_name: 'DORIS', component_name: 'DORIS_BE' }],
      values: [{ name: 'Doris BE CPU User', value: '${cpu_user}' }], properties: { display_unit: '%', max_limit: '100' } },
    { widget_name: 'Doris BE Memory Free', default_section_name: 'DORIS_HEATMAPS', description: 'Free memory of the Doris BE host.', widget_type: 'HEATMAP', is_visible: true,
      metrics: [{ name: 'mem_free', metric_path: 'metrics/memory/mem_free', service_name: 'DORIS', component_name: 'DORIS_BE' }],
      values: [{ name: 'Doris BE Memory Free', value: '${mem_free}' }], properties: { display_unit: 'GB', max_limit: '32' } },
    { widget_name: 'Doris BE Disk Free', default_section_name: 'DORIS_HEATMAPS', description: 'Free disk of the Doris BE host.', widget_type: 'HEATMAP', is_visible: true,
      metrics: [{ name: 'disk_free', metric_path: 'metrics/disk/disk_free', service_name: 'DORIS', component_name: 'DORIS_BE' }],
      values: [{ name: 'Doris BE Disk Free', value: '${disk_free}' }], properties: { display_unit: 'GB', max_limit: '200' } }
  ]
};
d.layouts = d.layouts.filter(l => l.section_name !== 'DORIS_HEATMAPS');
d.layouts.push(hm);
fs.writeFileSync(p, JSON.stringify(d, null, 2));
console.log('layouts:', d.layouts.map(l => l.section_name).join(', '));
