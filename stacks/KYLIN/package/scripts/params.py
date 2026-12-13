#!/usr/bin/env python3
"""
Ambari params for Kylin.
"""

import os

from resource_management.libraries.script.script import Script

config = Script.get_config()


def _conf(type_name, key, default=None):
    try:
        return config['configurations'][type_name][key]
    except Exception:
        return default


kylin_home = _conf('kylin-env', 'kylin_home', '/data/kylin/apache-kylin-5.0.5-bin')
kylin_user = _conf('kylin-env', 'kylin_user', 'root')
java_home = _conf('kylin-env', 'java_home', '/usr/lib/jvm/java-1.8.0-openjdk')
kylin_heap_size = _conf('kylin-env', 'kylin_heap_size', '2048')
hadoop_conf_dir = _conf('kylin-env', 'hadoop_conf_dir', '/etc/hadoop/conf')

server_port = _conf('kylin-properties', 'server_port', '7070')
server_mode = _conf('kylin-properties', 'server_mode', 'all')
zk_connect_string = _conf('kylin-properties', 'zk_connect_string',
                          'ambari-node1.example.com:2181,ambari-node2.example.com:2181,ambari-node3.example.com:2181')
metadata_url = _conf('kylin-properties', 'metadata_url',
                     'kylin_metadata@jdbc,driverClassName=org.postgresql.Driver,'
                     'url=jdbc:postgresql://localhost:5432/kylin,username=kylin,password=CHANGE_ME')
hdfs_working_dir = _conf('kylin-properties', 'hdfs_working_dir', '/kylin')

hostname = config.get('hostname', 'localhost')

kylin_bin_dir = os.path.join(kylin_home, 'bin')
kylin_conf_dir = os.path.join(kylin_home, 'conf')
kylin_conf = os.path.join(kylin_conf_dir, 'kylin.properties')
kylin_setenv = os.path.join(kylin_conf_dir, 'setenv.sh')
kylin_log_dir = os.path.join(kylin_home, 'logs')
spark_home = os.path.join(kylin_home, 'spark')
kylin_server_log4j = os.path.join(kylin_home, 'server', 'conf', 'kylin-server-log4j.xml')
