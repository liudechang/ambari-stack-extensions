import json
import urllib.request
import urllib.error
import base64

BASE = 'http://192.0.2.11:8080/api/v1'
AUTH = 'Basic ' + base64.b64encode(b'admin:CHANGE_ME').decode()
CLUSTER = 'poc'

SERVICES = [
    ('KIBANA', 'KIBANA_SERVER', 'Kibana'),
    ('LOGSTASH', 'LOGSTASH_SERVER', 'Logstash'),
]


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


def metric(service, comp, name, path):
    return {'name': name, 'metric_path': path, 'service_name': service, 'component_name': comp}


def summary_widgets(service, comp, title):
    return [
        (title + ' CPU Usage', 'GRAPH',
         [metric(service, comp, 'cpu_user', 'metrics/cpu/cpu_user'),
          metric(service, comp, 'cpu_system', 'metrics/cpu/cpu_system')],
         [{'name': 'User', 'value': '${cpu_user}'}, {'name': 'System', 'value': '${cpu_system}'}],
         {'graph_type': 'LINE', 'time_range': '1', 'display_unit': '%'}),
        (title + ' Memory Usage', 'GRAPH',
         [metric(service, comp, 'mem_total', 'metrics/memory/mem_total'),
          metric(service, comp, 'mem_free', 'metrics/memory/mem_free')],
         [{'name': 'Total', 'value': '${mem_total/1048576}'}, {'name': 'Free', 'value': '${mem_free/1048576}'}],
         {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'GB'}),
        (title + ' Disk Usage', 'GRAPH',
         [metric(service, comp, 'disk_total', 'metrics/disk/disk_total'),
          metric(service, comp, 'disk_free', 'metrics/disk/disk_free')],
         [{'name': 'Total', 'value': '${disk_total/1048576}'}, {'name': 'Free', 'value': '${disk_free/1048576}'}],
         {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'GB'}),
        (title + ' Network I/O', 'GRAPH',
         [metric(service, comp, 'bytes_in', 'metrics/network/bytes_in'),
          metric(service, comp, 'bytes_out', 'metrics/network/bytes_out')],
         [{'name': 'In', 'value': '${bytes_in/1024}'}, {'name': 'Out', 'value': '${bytes_out/1024}'}],
         {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'KB'}),
    ]


def heatmap_widgets(service, comp, title):
    return [
        (title + ' CPU User', 'HEATMAP', [metric(service, comp, 'cpu_user', 'metrics/cpu/cpu_user')],
         [{'name': 'CPU User', 'value': '${cpu_user}'}], {'display_unit': '%', 'max_limit': '100'}),
        (title + ' CPU System', 'HEATMAP', [metric(service, comp, 'cpu_system', 'metrics/cpu/cpu_system')],
         [{'name': 'CPU System', 'value': '${cpu_system}'}], {'display_unit': '%', 'max_limit': '100'}),
        (title + ' Memory Free', 'HEATMAP', [metric(service, comp, 'mem_free', 'metrics/memory/mem_free')],
         [{'name': 'Memory Free', 'value': '${mem_free/1048576}'}], {'display_unit': 'GB', 'max_limit': '32'}),
        (title + ' Disk Free', 'HEATMAP', [metric(service, comp, 'disk_free', 'metrics/disk/disk_free')],
         [{'name': 'Disk Free', 'value': '${disk_free/1048576}'}], {'display_unit': 'GB', 'max_limit': '200'}),
        (title + ' Network In', 'HEATMAP', [metric(service, comp, 'bytes_in', 'metrics/network/bytes_in')],
         [{'name': 'Network In', 'value': '${bytes_in/1024}'}], {'display_unit': 'KB', 'max_limit': '100000'}),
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
            print(json.dumps(resp)[:400])
            continue
        href = resp.get('resources', [{}])[0].get('href', '')
        ids.append(int(href.rstrip('/').split('/')[-1]))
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
    print('layout', layout_name, '->', status, json.dumps(resp)[:200])


for service, comp, title in SERVICES:
    print('=== %s ===' % service)
    sids = create_widgets(summary_widgets(service, comp, title))
    if sids:
        create_layout('default_%s_dashboard' % service.lower(), 'Standard %s Dashboard' % title,
                      '%s_SUMMARY' % service, sids)
    hids = create_widgets(heatmap_widgets(service, comp, title))
    if hids:
        create_layout('default_%s_heatmap' % service.lower(), 'Standard %s Heatmap' % title,
                      '%s_HEATMAPS' % service, hids)
