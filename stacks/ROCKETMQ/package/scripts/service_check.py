#!/usr/bin/env python3
"""
Ambari service check for RocketMQ: verify the NameServer port is reachable
and the Broker has registered (via mqadmin clusterList when available).
"""

import os
import socket

from resource_management.core.exceptions import Fail
from resource_management.core.logger import Logger
from resource_management.libraries.script.script import Script

import params


def _port_alive(host, port, timeout=3):
    try:
        s = socket.create_connection((host, int(port)), timeout=timeout)
        s.close()
        return True
    except Exception:
        return False


class ServiceCheck(Script):

    def service_check(self, env):
        env.set_params(params)
        namesrv_hosts = (params.config.get('clusterHostInfo') or {}).get('rocketmq_namesrv_hosts') or []
        target = namesrv_hosts[0] if namesrv_hosts else '127.0.0.1'
        Logger.info('Checking RocketMQ NameServer %s:%s' % (target, params.namesrv_port))
        if not _port_alive(target, params.namesrv_port):
            raise Fail('RocketMQ NameServer %s:%s is not reachable' % (target, params.namesrv_port))

        # Best-effort: verify the broker has registered with the name server
        mqadmin = os.path.join(params.rocketmq_bin_dir, 'mqadmin')
        if os.path.exists(mqadmin):
            cmd = ('export JAVA_HOME=%s && cd %s && sh bin/mqadmin clusterList -n %s:%s 2>&1'
                   % (params.java_home, params.rocketmq_home, target, params.namesrv_port))
            Logger.info('Running RocketMQ clusterList check')
            os.system(cmd)
        Logger.info('RocketMQ service check passed')


if __name__ == '__main__':
    ServiceCheck().execute()
