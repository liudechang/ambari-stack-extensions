#!/usr/bin/env python3
"""
Ambari params for Elasticsearch.
"""

import os
import socket

from resource_management.libraries.script.script import Script

config = Script.get_config()


def _conf(type_name, key, default=None):
    try:
        return config['configurations'][type_name][key]
    except Exception:
        return default


def _bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ('true', '1', 'yes')


def _str(value, default=''):
    if value is None:
        return default
    return str(value).strip()


elasticsearch_home = _str(
    _conf('elasticsearch-env', 'elasticsearch_home', '/data/elasticsearch/elasticsearch-9.2.3'),
    '/data/elasticsearch/elasticsearch-9.2.3')
elasticsearch_user = _str(
    _conf('elasticsearch-env', 'elasticsearch_user', 'elasticsearch'), 'elasticsearch')
heap_size = _str(_conf('elasticsearch-env', 'heap_size', '1024'), '1024')
data_dir = _str(_conf('elasticsearch-env', 'data_dir', '/data/elasticsearch/data'),
                '/data/elasticsearch/data')
log_dir = _str(_conf('elasticsearch-env', 'log_dir', '/data/elasticsearch/logs'),
               '/data/elasticsearch/logs')
pid_dir = _str(_conf('elasticsearch-env', 'pid_dir', '/data/elasticsearch/run'),
               '/data/elasticsearch/run')
snapshot_repo_path = _str(
    _conf('elasticsearch-env', 'snapshot_repo_path', '/data/elasticsearch/snapshots'),
    '/data/elasticsearch/snapshots')

hostname = _str(
    config.get('hostname')
    or config.get('agentLevelParams', {}).get('hostname')
    or socket.getfqdn()
    or socket.gethostname(), 'localhost')
cluster_name = _str(_conf('elasticsearch-site', 'cluster_name', 'poc-es'), 'poc-es')
node_name = _str(_conf('elasticsearch-site', 'node_name', '')) or hostname
http_port = _str(_conf('elasticsearch-site', 'http_port', '9200'), '9200')
transport_port = _str(_conf('elasticsearch-site', 'transport_port', '9300'), '9300')
network_host = _str(_conf('elasticsearch-site', 'network_host', '0.0.0.0'), '0.0.0.0')
discovery_type = _str(_conf('elasticsearch-site', 'discovery_type', 'single-node'), 'single-node')
xpack_security_enabled = _bool(_conf('elasticsearch-site', 'xpack_security_enabled', True), True)
xpack_security_http_ssl_enabled = _bool(
    _conf('elasticsearch-site', 'xpack_security_http_ssl_enabled', False))
xpack_ml_enabled = _bool(_conf('elasticsearch-site', 'xpack_ml_enabled', False))
bootstrap_memory_lock = _bool(_conf('elasticsearch-site', 'bootstrap_memory_lock', False))
http_cors_enabled = _bool(_conf('elasticsearch-site', 'http_cors_enabled', True), True)
http_cors_allow_origin = _str(_conf('elasticsearch-site', 'http_cors_allow_origin', '*'), '*')

config_yml = os.path.join(elasticsearch_home, 'config', 'elasticsearch.yml')
heap_options = os.path.join(elasticsearch_home, 'config', 'jvm.options.d', 'heap.options')
bin_elasticsearch = os.path.join(elasticsearch_home, 'bin', 'elasticsearch')
pid_file = os.path.join(pid_dir, 'elasticsearch.pid')
