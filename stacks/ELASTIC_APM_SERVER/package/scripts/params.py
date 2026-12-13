#!/usr/bin/env python3
"""
Ambari params for Elastic APM Server.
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


apm_server_home = _str(
    _conf('apm-server-env', 'apm_server_home', '/data/apm-server/apm-server-9.2.3-linux-x86_64'),
    '/data/apm-server/apm-server-9.2.3-linux-x86_64')
apm_server_user = _str(
    _conf('apm-server-env', 'apm_server_user', 'apm-server'), 'apm-server')
log_dir = _str(_conf('apm-server-env', 'log_dir', '/data/apm-server/logs'),
               '/data/apm-server/logs')
pid_dir = _str(_conf('apm-server-env', 'pid_dir', '/data/apm-server/run'),
               '/data/apm-server/run')

listen_host = _str(_conf('apm-server-site', 'listen_host', '0.0.0.0'), '0.0.0.0')
listen_port = _str(_conf('apm-server-site', 'listen_port', '8200'), '8200')
elasticsearch_hosts = _str(_conf('apm-server-site', 'elasticsearch_hosts',
                                 'http://ambari-node2.example.com:9200'),
                           'http://ambari-node2.example.com:9200')
kibana_host = _str(_conf('apm-server-site', 'kibana_host', 'http://ambari-node2.example.com:5601'),
                   'http://ambari-node2.example.com:5601')
elasticsearch_username = _str(
    _conf('apm-server-site', 'elasticsearch_username', 'apm_system'), 'apm_system')
elasticsearch_password = _str(
    _conf('apm-server-site', 'elasticsearch_password', 'CHANGE_ME'), 'CHANGE_ME')
kibana_username = _str(
    _conf('apm-server-site', 'kibana_username', 'kibana_system'), 'kibana_system')
kibana_password = _str(
    _conf('apm-server-site', 'kibana_password', 'CHANGE_ME'), 'CHANGE_ME')
secret_token = _str(_conf('apm-server-site', 'secret_token', ''), '')

config_yml = os.path.join(apm_server_home, 'apm-server.yml')
bin_apm_server = os.path.join(apm_server_home, 'apm-server')
pid_file = os.path.join(pid_dir, 'apm-server.pid')
