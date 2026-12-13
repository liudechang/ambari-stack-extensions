#!/usr/bin/env python3
"""
Ambari command script for RocketMQ Broker.
"""

import os
import socket
import time

from resource_management.core.exceptions import ComponentIsNotRunning, Fail
from resource_management.core.logger import Logger
from resource_management.core.resources.system import Directory, Execute, File
from resource_management.libraries.script.script import Script


def _port_alive(host, port, timeout=3):
    try:
        s = socket.create_connection((host, int(port)), timeout=timeout)
        s.close()
        return True
    except Exception:
        return False


def _wait_port(host, port, timeout=90):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _port_alive(host, port):
            return True
        time.sleep(2)
    return False


class RocketmqBroker(Script):

    def _prepare_dirs(self, params):
        Directory(params.log_dir, create_parents=True, owner=params.rocketmq_user,
                  group=params.rocketmq_user, mode=0o755)
        Directory(params.store_path, create_parents=True, owner=params.rocketmq_user,
                  group=params.rocketmq_user, mode=0o755)

    def _tune_jvm(self, params):
        runbroker = os.path.join(params.rocketmq_bin_dir, 'runbroker.sh')
        if not os.path.exists(runbroker):
            raise Fail('RocketMQ runbroker.sh not found: %s' % runbroker)
        data = open(runbroker).read()
        heap = '%sM' % params.broker_heap_size
        if '-Xms8g -Xmx8g' in data:
            data = data.replace('-Xms8g -Xmx8g', '-Xms%s -Xmx%s' % (heap, heap))
            open(runbroker, 'w').write(data)
            Logger.info('Adjusted Broker JVM heap to %s' % heap)

    def _broker_conf(self, params):
        lines = [
            'brokerClusterName=%s' % params.broker_cluster_name,
            'brokerName=%s' % params.broker_name,
            'brokerId=%s' % params.broker_id,
            'listenPort=%s' % params.broker_port,
            'namesrvAddr=%s' % params.namesrv_addr,
            'brokerIP1=%s' % params.broker_ip1,
            'storePathRootDir=%s' % params.store_path,
            'storePathCommitLog=%s/commitlog' % params.store_path,
            'brokerRole=%s' % params.broker_role,
            'flushDiskType=%s' % params.flush_disk_type,
            'fileReservedTime=%s' % params.file_reserved_time,
            'deleteWhen=%s' % params.delete_when,
            'autoCreateTopicEnable=true',
            'autoCreateSubscriptionGroup=true',
        ]
        return '\n'.join(lines) + '\n'

    def install(self, env):
        import params
        env.set_params(params)
        if not os.path.exists(os.path.join(params.rocketmq_bin_dir, 'mqbroker')):
            raise Fail('RocketMQ binaries not found at %s' % params.rocketmq_home)
        self._prepare_dirs(params)

    def configure(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self._prepare_dirs(params)
        self._tune_jvm(params)
        Logger.info('Writing RocketMQ broker config: %s' % params.broker_conf)
        File(params.broker_conf, content=self._broker_conf(params),
             owner=params.rocketmq_user, group=params.rocketmq_user, mode=0o644)

    def start(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self.configure(env)
        if _port_alive('127.0.0.1', params.broker_port):
            Logger.info('Broker already listening on %s' % params.broker_port)
            return
        cmd = ('export JAVA_HOME=%s && cd %s && '
               'nohup sh bin/mqbroker -c %s > %s 2>&1 &'
               % (params.java_home, params.rocketmq_home,
                  params.broker_conf, params.broker_log_file))
        Logger.info('Starting RocketMQ Broker')
        Execute(cmd, user=params.rocketmq_user, logoutput=True)
        if not _wait_port('127.0.0.1', params.broker_port, 90):
            raise Fail('Broker failed to listen on port %s' % params.broker_port)

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        cmd = ('export JAVA_HOME=%s && cd %s && sh bin/mqshutdown broker || true; '
               'pkill -f "BrokerStartup" || true'
               % (params.java_home, params.rocketmq_home))
        Logger.info('Stopping RocketMQ Broker')
        Execute(cmd, user=params.rocketmq_user, logoutput=True, ignore_failures=True)

    def status(self, env):
        import params
        if not _port_alive('127.0.0.1', params.broker_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    RocketmqBroker().execute()
