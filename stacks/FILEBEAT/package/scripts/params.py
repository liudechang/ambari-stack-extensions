#!/usr/bin/env python3
"""
Ambari params for Filebeat.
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


filebeat_home = _str(
    _conf('filebeat-env', 'filebeat_home', '/data/filebeat/filebeat-9.2.3-linux-x86_64'),
    '/data/filebeat/filebeat-9.2.3-linux-x86_64')
run_as_user = _str(_conf('filebeat-env', 'run_as_user', 'root'), 'root')
log_dir = _str(_conf('filebeat-env', 'log_dir', '/data/filebeat/logs'), '/data/filebeat/logs')
pid_dir = _str(_conf('filebeat-env', 'pid_dir', '/data/filebeat/run'), '/data/filebeat/run')
data_dir = _str(_conf('filebeat-env', 'data_dir', '/data/filebeat/data'), '/data/filebeat/data')

logstash_hosts = _str(_conf('filebeat-site', 'logstash_hosts', 'ambari-node3.example.com:5044'),
                      'ambari-node3.example.com:5044')
log_paths = _str(
    _conf('filebeat-site', 'log_paths',
          '/var/log/ambari-agent/ambari-agent.log,/var/log/ambari-server/ambari-server.out,'
          '/var/log/hadoop-hdfs/*.log,/var/log/hadoop-yarn/*.log,/var/log/hbase/*.log'),
    '/var/log/ambari-agent/ambari-agent.log,/var/log/ambari-server/ambari-server.out,'
    '/var/log/hadoop-hdfs/*.log,/var/log/hadoop-yarn/*.log,/var/log/hbase/*.log')

config_yml = os.path.join(filebeat_home, 'filebeat.yml')
bin_filebeat = os.path.join(filebeat_home, 'filebeat')
pid_file = os.path.join(pid_dir, 'filebeat.pid')
