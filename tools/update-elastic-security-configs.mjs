// 为 Elastic 家族服务提交启用 Security 后的配置（v3）
const BASE = 'http://192.0.2.11:8080/api/v1';
const AUTH = 'Basic ' + Buffer.from('admin:CHANGE_ME').toString('base64');
const CLUSTER = 'poc';

const UPDATES = {
  ELASTICSEARCH: {
    'elasticsearch-site': {
      xpack_security_enabled: 'true',
      xpack_security_http_ssl_enabled: 'false',
    },
  },
  KIBANA: {
    'kibana-site': {
      elasticsearch_username: 'kibana_system',
      elasticsearch_password: 'CHANGE_ME',
    },
  },
  LOGSTASH: {
    'logstash-site': {
      elasticsearch_username: 'logstash_internal',
      elasticsearch_password: 'CHANGE_ME',
    },
  },
  METRICBEAT: {
    'metricbeat-site': {
      elasticsearch_username: 'beats_writer',
      elasticsearch_password: 'CHANGE_ME',
      monitoring_username: 'stack_monitor',
      monitoring_password: 'CHANGE_ME',
    },
  },
  HEARTBEAT: {
    'heartbeat-site': {
      elasticsearch_username: 'beats_writer',
      elasticsearch_password: 'CHANGE_ME',
      monitor_elasticsearch_username: 'es_reader',
      monitor_elasticsearch_password: 'CHANGE_ME',
    },
  },
  ELASTIC_APM_SERVER: {
    'apm-server-site': {
      elasticsearch_username: 'apm_system',
      elasticsearch_password: 'CHANGE_ME',
      kibana_username: 'kibana_system',
      kibana_password: 'CHANGE_ME',
    },
  },
};

async function main() {
  for (const [service, extra] of Object.entries(UPDATES)) {
    const listUrl = `${BASE}/clusters/${CLUSTER}/configurations/service_config_versions?service_name.in(${service})&is_current=true&fields=*`;
    const lr = await fetch(listUrl, { headers: { Authorization: AUTH } });
    const lj = await lr.json();
    const configs = [];
    for (const item of lj.items || []) {
      for (const c of item.configurations || []) {
        const props = { ...(c.properties || {}) };
        if (extra[c.type]) Object.assign(props, extra[c.type]);
        configs.push({ type: c.type, tag: 'v3', properties: props });
      }
    }
    if (!configs.length) {
      console.log(service, 'NO CONFIGS');
      continue;
    }
    const pr = await fetch(`${BASE}/clusters/${CLUSTER}`, {
      method: 'PUT',
      headers: { Authorization: AUTH, 'Content-Type': 'application/json' },
      body: JSON.stringify({ Clusters: { desired_config: configs } }),
    });
    const text = await pr.text();
    console.log(service, pr.status, text.slice(0, 160));
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
