#!/usr/bin/env python3
"""
Ambari params for Logstash.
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


logstash_home = _str(_conf('logstash-env', 'logstash_home', '/data/logstash/logstash-9.2.3'),
                     '/data/logstash/logstash-9.2.3')
logstash_user = _str(_conf('logstash-env', 'logstash_user', 'logstash'), 'logstash')
heap_size = _str(_conf('logstash-env', 'heap_size', '512'), '512')
data_dir = _str(_conf('logstash-env', 'data_dir', '/data/logstash/data'), '/data/logstash/data')
log_dir = _str(_conf('logstash-env', 'log_dir', '/data/logstash/logs'), '/data/logstash/logs')
pid_dir = _str(_conf('logstash-env', 'pid_dir', '/data/logstash/run'), '/data/logstash/run')

api_port = _str(_conf('logstash-site', 'api_port', '9600'), '9600')
beats_port = _str(_conf('logstash-site', 'beats_port', '5044'), '5044')
tcp_port = _str(_conf('logstash-site', 'tcp_port', '5000'), '5000')
elasticsearch_hosts = _str(_conf('logstash-site', 'elasticsearch_hosts',
                                 'http://ambari-node2.example.com:9200'),
                           'http://ambari-node2.example.com:9200')
elasticsearch_username = _str(
    _conf('logstash-site', 'elasticsearch_username', 'logstash_internal'), 'logstash_internal')
elasticsearch_password = _str(
    _conf('logstash-site', 'elasticsearch_password', 'CHANGE_ME'), 'CHANGE_ME')
pipeline_workers = _str(_conf('logstash-site', 'pipeline_workers', '2'), '2')

config_yml = os.path.join(logstash_home, 'config', 'logstash.yml')
pipeline_conf = os.path.join(logstash_home, 'config', 'poc-pipeline.conf')
jvm_options = os.path.join(logstash_home, 'config', 'jvm.options')
bin_logstash = os.path.join(logstash_home, 'bin', 'logstash')
pid_file = os.path.join(pid_dir, 'logstash.pid')
