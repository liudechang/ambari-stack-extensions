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


updates = {
    52: {  # FE Memory
        'values': [{'name': 'Total', 'value': '${mem_total/1048576}'}, {'name': 'Free', 'value': '${mem_free/1048576}'}],
        'properties': {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'GB'},
    },
    53: {  # FE Disk
        'values': [{'name': 'Total', 'value': '${disk_total/1048576}'}, {'name': 'Free', 'value': '${disk_free/1048576}'}],
        'properties': {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'GB'},
    },
    55: {  # BE Memory
        'values': [{'name': 'Total', 'value': '${mem_total/1048576}'}, {'name': 'Free', 'value': '${mem_free/1048576}'}],
        'properties': {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'GB'},
    },
    56: {  # BE Network
        'values': [{'name': 'In', 'value': '${bytes_in/1024}'}, {'name': 'Out', 'value': '${bytes_out/1024}'}],
        'properties': {'graph_type': 'LINE', 'time_range': '1', 'display_unit': 'KB'},
    },
    58: {  # heatmap FE Memory Free
        'values': [{'name': 'Doris FE Memory Free', 'value': '${mem_free/1048576}'}],
        'properties': {'display_unit': 'GB', 'max_limit': '32'},
    },
    60: {  # heatmap BE Memory Free
        'values': [{'name': 'Doris BE Memory Free', 'value': '${mem_free/1048576}'}],
        'properties': {'display_unit': 'GB', 'max_limit': '32'},
    },
    61: {  # heatmap BE Disk Free
        'values': [{'name': 'Doris BE Disk Free', 'value': '${disk_free/1048576}'}],
        'properties': {'display_unit': 'GB', 'max_limit': '200'},
    },
}

for wid, upd in updates.items():
    status, resp = call('GET', '/clusters/%s/widgets/%d?fields=*' % (CLUSTER, wid))
    if status != 200:
        print('get widget', wid, 'failed', status)
        continue
    wi = resp['WidgetInfo']
    body = {'WidgetInfo': {
        'cluster_name': CLUSTER,
        'widget_name': wi['widget_name'],
        'widget_type': wi['widget_type'],
        'scope': wi.get('scope') or 'CLUSTER',
        'author': wi.get('author') or 'ambari',
        'description': wi.get('description'),
        'metrics': json.loads(wi['metrics']) if isinstance(wi.get('metrics'), str) else wi.get('metrics'),
        'values': upd['values'],
        'properties': upd['properties'],
    }}
    status, resp = call('PUT', '/clusters/%s/widgets/%d' % (CLUSTER, wid), body)
    print('update widget', wid, wi['widget_name'], '->', status)
