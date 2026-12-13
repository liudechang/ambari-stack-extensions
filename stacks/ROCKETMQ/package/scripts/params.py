#!/usr/bin/env python3
"""
Ambari params for RocketMQ.
"""

import glob
import os
import socket

from resource_management.libraries.script.script import Script

config = Script.get_config()
hostname = config.get('hostname', 'localhost')


def _conf(type_name, key, default=None):
    try:
        return config['configurations'][type_name][key]
    except Exception:
        return default


rocketmq_home = _conf('rocketmq-env', 'rocketmq_home', '/data/rocketmq/rocketmq-all-5.5.1-bin-release')
rocketmq_user = _conf('rocketmq-env', 'rocketmq_user', 'root')
java_home = _conf('rocketmq-env', 'java_home', '/usr/lib/jvm/java-1.8.0-openjdk')
namesrv_heap_size = _conf('rocketmq-env', 'namesrv_heap_size', '512')
broker_heap_size = _conf('rocketmq-env', 'broker_heap_size', '1024')
log_dir = _conf('rocketmq-env', 'log_dir', '/data/rocketmq/logs')

dashboard_enabled = str(_conf('rocketmq-env', 'dashboard_enabled', 'true')).lower() == 'true'
dashboard_home = _conf('rocketmq-env', 'dashboard_home', '/data/rocketmq/dashboard')
dashboard_port = _conf('rocketmq-env', 'dashboard_port', '8081')
dashboard_heap_size = _conf('rocketmq-env', 'dashboard_heap_size', '512')
dashboard_log_file = os.path.join(log_dir, 'dashboard.out')
try:
    _dash_jars = sorted(glob.glob(os.path.join(dashboard_home, 'rocketmq-dashboard-*.jar')))
    dashboard_jar = _dash_jars[-1] if _dash_jars else ''
except Exception:
    dashboard_jar = ''

namesrv_port = _conf('namesrv', 'listen_port', '9876')

broker_ip1 = _conf('broker', 'broker_ip1', '') or ''
if not broker_ip1.strip():
    try:
        broker_ip1 = socket.gethostbyname(hostname)
    except Exception:
        broker_ip1 = ''

broker_cluster_name = _conf('broker', 'broker_cluster_name', 'DefaultCluster')
broker_name = _conf('broker', 'broker_name', 'broker-a')
broker_id = _conf('broker', 'broker_id', '0')
broker_port = _conf('broker', 'listen_port', '10911')
namesrv_addr = _conf('broker', 'namesrv_addr', '') or ''
store_path = _conf('broker', 'store_path', '/data/rocketmq/store')
broker_role = _conf('broker', 'broker_role', 'ASYNC_MASTER')
flush_disk_type = _conf('broker', 'flush_disk_type', 'ASYNC_FLUSH')
file_reserved_time = _conf('broker', 'file_reserved_time', '48')
delete_when = _conf('broker', 'delete_when', '04')

if not namesrv_addr.strip():
    namesrv_hosts = (config.get('clusterHostInfo') or {}).get('rocketmq_namesrv_hosts') or []
    if namesrv_hosts:
        namesrv_addr = ';'.join('%s:%s' % (h, namesrv_port) for h in namesrv_hosts)
    else:
        namesrv_addr = '127.0.0.1:%s' % namesrv_port

rocketmq_bin_dir = os.path.join(rocketmq_home, 'bin')
rocketmq_conf_dir = os.path.join(rocketmq_home, 'conf')
broker_conf = os.path.join(rocketmq_conf_dir, 'broker.conf')
namesrv_log_file = os.path.join(log_dir, 'namesrv.out')
broker_log_file = os.path.join(log_dir, 'broker.out')
