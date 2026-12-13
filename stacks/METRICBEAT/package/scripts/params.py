#!/usr/bin/env python3
"""
Ambari params for Metricbeat.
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


def _str(value, default=''):
    if value is None:
        return default
    return str(value).strip()


metricbeat_home = _str(
    _conf('metricbeat-env', 'metricbeat_home', '/data/metricbeat/metricbeat-9.2.3-linux-x86_64'),
    '/data/metricbeat/metricbeat-9.2.3-linux-x86_64')
metricbeat_user = _str(_conf('metricbeat-env', 'metricbeat_user', 'metricbeat'), 'metricbeat')
log_dir = _str(_conf('metricbeat-env', 'log_dir', '/data/metricbeat/logs'),
               '/data/metricbeat/logs')
pid_dir = _str(_conf('metricbeat-env', 'pid_dir', '/data/metricbeat/run'),
               '/data/metricbeat/run')
data_dir = _str(_conf('metricbeat-env', 'data_dir', '/data/metricbeat/data'),
                '/data/metricbeat/data')

elasticsearch_hosts = _str(_conf('metricbeat-site', 'elasticsearch_hosts',
                                 'http://ambari-node2.example.com:9200'),
                           'http://ambari-node2.example.com:9200')
kibana_host = _str(_conf('metricbeat-site', 'kibana_host', 'http://ambari-node2.example.com:5601'),
                   'http://ambari-node2.example.com:5601')
period = _str(_conf('metricbeat-site', 'period', '10s'), '10s')
stack_monitoring_host = _str(
    _conf('metricbeat-site', 'stack_monitoring_host', 'ambari-node1.example.com'),
    'ambari-node1.example.com')
elasticsearch_username = _str(
    _conf('metricbeat-site', 'elasticsearch_username', 'beats_writer'), 'beats_writer')
elasticsearch_password = _str(
    _conf('metricbeat-site', 'elasticsearch_password', 'CHANGE_ME'), 'CHANGE_ME')
monitoring_username = _str(
    _conf('metricbeat-site', 'monitoring_username', 'stack_monitor'), 'stack_monitor')
monitoring_password = _str(
    _conf('metricbeat-site', 'monitoring_password', 'CHANGE_ME'), 'CHANGE_ME')
hostname = _str(
    config.get('hostname')
    or config.get('agentLevelParams', {}).get('hostname')
    or socket.getfqdn()
    or socket.gethostname(), 'localhost')

config_yml = os.path.join(metricbeat_home, 'metricbeat.yml')
bin_metricbeat = os.path.join(metricbeat_home, 'metricbeat')
pid_file = os.path.join(pid_dir, 'metricbeat.pid')
