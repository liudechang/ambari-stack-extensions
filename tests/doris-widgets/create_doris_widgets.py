import json
import urllib.request
import base64

BASE = 'http://localhost:8080/api/v1'
AUTH = 'Basic ' + base64.b64encode(b'admin:CHANGE_ME').decode()
CLUSTER = 'poc'


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header('Authorization', AUTH)
    req.add_header('Content-Type', 'application/json')
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode()
            return r.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or '{}')


def metric(name, path, comp):
    return {'name': name, 'metric_path': path, 'service_name': 'DORIS', 'component_name': comp}


summary_widgets = [
    ('Doris FE CPU Usage', 'GRAPH',
     [metric('cpu_user', 'metrics/cpu/cpu_user', 'DORIS_FE'), metric('cpu_system', 'metrics/cpu/cpu_system', 'DORIS_FE')],
     [{'name': 'User', 'value': '${cpu_user}'}, {'name': 'System', 'value': '${cpu_system}'}],
     {'graph_type': 'LINE', 'time_range': '1', 'display_unit': '%'}),
    ('Doris FE Memory Usage', 'GRAPH',
     [metric('mem_total', 'metrics/memory/mem_total', 'DORIS_FE'), metric('mem_free', 'metrics/memory/mem_free', 'DORIS_FE')],
     [{'name': 'Total', 'value': '${mem_total}'}, {'name': 'Free', 'value': '${mem_free}'}],
     {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'GB'}),
    ('Doris FE Disk Usage', 'GRAPH',
     [metric('disk_total', 'metrics/disk/disk_total', 'DORIS_FE'), metric('disk_free', 'metrics/disk/disk_free', 'DORIS_FE')],
     [{'name': 'Total', 'value': '${disk_total}'}, {'name': 'Free', 'value': '${disk_free}'}],
     {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'GB'}),
    ('Doris BE CPU Usage', 'GRAPH',
     [metric('cpu_user', 'metrics/cpu/cpu_user', 'DORIS_BE'), metric('cpu_system', 'metrics/cpu/cpu_system', 'DORIS_BE')],
     [{'name': 'User', 'value': '${cpu_user}'}, {'name': 'System', 'value': '${cpu_system}'}],
     {'graph_type': 'LINE', 'time_range': '1', 'display_unit': '%'}),
    ('Doris BE Memory Usage', 'GRAPH',
     [metric('mem_total', 'metrics/memory/mem_total', 'DORIS_BE'), metric('mem_free', 'metrics/memory/mem_free', 'DORIS_BE')],
     [{'name': 'Total', 'value': '${mem_total}'}, {'name': 'Free', 'value': '${mem_free}'}],
     {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'GB'}),
    ('Doris BE Network I/O', 'GRAPH',
     [metric('bytes_in', 'metrics/network/bytes_in', 'DORIS_BE'), metric('bytes_out', 'metrics/network/bytes_out', 'DORIS_BE')],
     [{'name': 'In', 'value': '${bytes_in}'}, {'name': 'Out', 'value': '${bytes_out}'}],
     {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'KB'}),
]

heatmap_widgets = [
    ('Doris FE CPU User', 'HEATMAP', [metric('cpu_user', 'metrics/cpu/cpu_user', 'DORIS_FE')],
     [{'name': 'Doris FE CPU User', 'value': '${cpu_user}'}], {'display_unit': '%', 'max_limit': '100'}),
    ('Doris FE Memory Free', 'HEATMAP', [metric('mem_free', 'metrics/memory/mem_free', 'DORIS_FE')],
     [{'name': 'Doris FE Memory Free', 'value': '${mem_free}'}], {'display_unit': 'GB', 'max_limit': '32'}),
    ('Doris BE CPU User', 'HEATMAP', [metric('cpu_user', 'metrics/cpu/cpu_user', 'DORIS_BE')],
     [{'name': 'Doris BE CPU User', 'value': '${cpu_user}'}], {'display_unit': '%', 'max_limit': '100'}),
    ('Doris BE Memory Free', 'HEATMAP', [metric('mem_free', 'metrics/memory/mem_free', 'DORIS_BE')],
     [{'name': 'Doris BE Memory Free', 'value': '${mem_free}'}], {'display_unit': 'GB', 'max_limit': '32'}),
    ('Doris BE Disk Free', 'HEATMAP', [metric('disk_free', 'metrics/disk/disk_free', 'DORIS_BE')],
     [{'name': 'Doris BE Disk Free', 'value': '${disk_free}'}], {'display_unit': 'GB', 'max_limit': '200'}),
]


def create_widgets(widgets):
    ids = []
    for name, wtype, metrics, values, props in widgets:
        body = {'WidgetInfo': {
            'cluster_name': CLUSTER,
            'widget_name': name,
            'widget_type': wtype,
            'scope': 'CLUSTER',
            'author': 'ambari',
            'description': name,
            'metrics': metrics,
            'values': values,
            'properties': props,
        }}
        status, resp = call('POST', '/clusters/%s/widgets' % CLUSTER, body)
        print('widget', name, '->', status)
        if status not in (200, 201):
            print(json.dumps(resp)[:600])
            continue
        href = resp.get('resources', [{}])[0].get('href', '')
        wid = href.rstrip('/').split('/')[-1]
        ids.append(int(wid))
    return ids


def create_layout(layout_name, display_name, section, widget_ids):
    body = {'WidgetLayoutInfo': {
        'cluster_name': CLUSTER,
        'layout_name': layout_name,
        'display_name': display_name,
        'section_name': section,
        'scope': 'CLUSTER',
        'user_name': 'ambari',
        'widgets': [{'id': i} for i in widget_ids],
    }}
    status, resp = call('POST', '/clusters/%s/widget_layouts' % CLUSTER, body)
    print('layout', layout_name, '->', status, json.dumps(resp)[:300])


print('=== summary widgets ===')
sids = create_widgets(summary_widgets)
print('created:', sids)
if sids:
    create_layout('default_doris_dashboard', 'Standard Doris Dashboard', 'DORIS_SUMMARY', sids)

print('=== heatmap widgets ===')
hids = create_widgets(heatmap_widgets)
print('created:', hids)
if hids:
    create_layout('default_doris_heatmap', 'Standard Doris Heatmap', 'DORIS_HEATMAPS', hids)
