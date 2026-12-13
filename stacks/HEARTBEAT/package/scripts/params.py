#!/usr/bin/env python3
"""
Ambari params for Heartbeat.
"""

import os

from resource_management.libraries.script.script import Script

config = Script.get_config()


def _conf(type_name, key, default=None):
    try:
        return config['configurations'][type_name][key]
    except Exception:
        return default


def _str(value, default=''):
    if value is None:
        return default
    return str(value).strip()


heartbeat_home = _str(
    _conf('heartbeat-env', 'heartbeat_home', '/data/heartbeat/heartbeat-9.2.3-linux-x86_64'),
    '/data/heartbeat/heartbeat-9.2.3-linux-x86_64')
run_as_user = _str(_conf('heartbeat-env', 'run_as_user', 'root'), 'root')
log_dir = _str(_conf('heartbeat-env', 'log_dir', '/data/heartbeat/logs'),
               '/data/heartbeat/logs')
pid_dir = _str(_conf('heartbeat-env', 'pid_dir', '/data/heartbeat/run'),
               '/data/heartbeat/run')
data_dir = _str(_conf('heartbeat-env', 'data_dir', '/data/heartbeat/data'),
                '/data/heartbeat/data')

elasticsearch_hosts = _str(_conf('heartbeat-site', 'elasticsearch_hosts',
                                 'http://ambari-node2.example.com:9200'),
                           'http://ambari-node2.example.com:9200')
kibana_host = _str(_conf('heartbeat-site', 'kibana_host', 'http://ambari-node2.example.com:5601'),
                   'http://ambari-node2.example.com:5601')
elasticsearch_username = _str(
    _conf('heartbeat-site', 'elasticsearch_username', 'beats_writer'), 'beats_writer')
elasticsearch_password = _str(
    _conf('heartbeat-site', 'elasticsearch_password', 'CHANGE_ME'), 'CHANGE_ME')
monitor_elasticsearch_username = _str(
    _conf('heartbeat-site', 'monitor_elasticsearch_username', 'es_reader'), 'es_reader')
monitor_elasticsearch_password = _str(
    _conf('heartbeat-site', 'monitor_elasticsearch_password', 'CHANGE_ME'),
    'CHANGE_ME')

monitors = [
    ('elasticsearch', 'Elasticsearch',
     _str(_conf('heartbeat-site', 'monitor_elasticsearch_url', 'http://ambari-node2.example.com:9200/'),
          'http://ambari-node2.example.com:9200/')),
    ('kibana', 'Kibana',
     _str(_conf('heartbeat-site', 'monitor_kibana_url',
                'http://ambari-node2.example.com:5601/api/status'),
          'http://ambari-node2.example.com:5601/api/status')),
    ('logstash', 'Logstash',
     _str(_conf('heartbeat-site', 'monitor_logstash_url', 'http://ambari-node3.example.com:9600/'),
          'http://ambari-node3.example.com:9600/')),
    ('apm', 'APM Server',
     _str(_conf('heartbeat-site', 'monitor_apm_url', 'http://ambari-node2.example.com:8200/'),
          'http://ambari-node2.example.com:8200/')),
    ('ambari', 'Ambari',
     _str(_conf('heartbeat-site', 'monitor_ambari_url', 'http://ambari-node1.example.com:8080/'),
          'http://ambari-node1.example.com:8080/')),
]

config_yml = os.path.join(heartbeat_home, 'heartbeat.yml')
bin_heartbeat = os.path.join(heartbeat_home, 'heartbeat')
pid_file = os.path.join(pid_dir, 'heartbeat.pid')
