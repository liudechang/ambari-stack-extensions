#!/usr/bin/env python3
"""
Ambari params for Kibana.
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


kibana_home = _str(_conf('kibana-env', 'kibana_home', '/data/kibana/kibana-9.2.3'),
                   '/data/kibana/kibana-9.2.3')
kibana_user = _str(_conf('kibana-env', 'kibana_user', 'kibana'), 'kibana')
heap_size = _str(_conf('kibana-env', 'heap_size', '512'), '512')
data_dir = _str(_conf('kibana-env', 'data_dir', '/data/kibana/data'), '/data/kibana/data')
log_dir = _str(_conf('kibana-env', 'log_dir', '/data/kibana/logs'), '/data/kibana/logs')
pid_dir = _str(_conf('kibana-env', 'pid_dir', '/data/kibana/run'), '/data/kibana/run')

server_port = _str(_conf('kibana-site', 'server_port', '5601'), '5601')
server_host = _str(_conf('kibana-site', 'server_host', '0.0.0.0'), '0.0.0.0')
server_name = _str(_conf('kibana-site', 'server_name', 'poc-kibana'), 'poc-kibana')
i18n_locale = _str(_conf('kibana-site', 'i18n_locale', 'zh-CN'), 'zh-CN')
elasticsearch_hosts = _str(_conf('kibana-site', 'elasticsearch_hosts',
                                 'http://ambari-node2.example.com:9200'),
                           'http://ambari-node2.example.com:9200')
elasticsearch_username = _str(_conf('kibana-site', 'elasticsearch_username', 'kibana_system'),
                              'kibana_system')
elasticsearch_password = _str(_conf('kibana-site', 'elasticsearch_password', 'CHANGE_ME'),
                              'CHANGE_ME')
encrypted_saved_objects_key = _str(
    _conf('kibana-site', 'encrypted_saved_objects_key',
          'poc-kibana-encrypted-saved-objects-key-2026'),
    'poc-kibana-encrypted-saved-objects-key-2026')
security_encryption_key = _str(
    _conf('kibana-site', 'security_encryption_key',
          'poc-kibana-security-encryption-key-2026-xyz'),
    'poc-kibana-security-encryption-key-2026-xyz')
reporting_encryption_key = _str(
    _conf('kibana-site', 'reporting_encryption_key',
          'poc-kibana-reporting-encryption-key-2026'),
    'poc-kibana-reporting-encryption-key-2026')

config_yml = os.path.join(kibana_home, 'config', 'kibana.yml')
node_options = os.path.join(kibana_home, 'config', 'node.options')
bin_kibana = os.path.join(kibana_home, 'bin', 'kibana')
pid_file = os.path.join(pid_dir, 'kibana.pid')
