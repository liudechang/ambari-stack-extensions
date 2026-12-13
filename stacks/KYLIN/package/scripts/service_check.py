#!/usr/bin/env python3
"""
Ambari service check for Kylin: verify the Kylin Server REST endpoint.
"""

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
        kylin_hosts = (params.config.get('clusterHostInfo') or {}).get('kylin_server_hosts') or []
        target = kylin_hosts[0] if kylin_hosts else '127.0.0.1'
        Logger.info('Checking Kylin Server %s:%s' % (target, params.server_port))
        if not _port_alive(target, params.server_port):
            raise Fail('Kylin Server %s:%s is not reachable' % (target, params.server_port))
        Logger.info('Kylin service check passed')


if __name__ == '__main__':
    ServiceCheck().execute()
