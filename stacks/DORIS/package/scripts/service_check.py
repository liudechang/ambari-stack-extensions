#!/usr/bin/env python3
"""
Doris service check: verify FE and BE HTTP ports on the local host.
"""

import socket

from resource_management.core.exceptions import ComponentIsNotRunning
from resource_management.core.logger import Logger
from resource_management.libraries.script.script import Script


def _port_alive(host, port, timeout=3):
    try:
        s = socket.create_connection((host, int(port)), timeout=timeout)
        s.close()
        return True
    except Exception:
        return False


class ServiceCheck(Script):

    def service_check(self, env):
        import params
        env.set_params(params)

        checked = False
        if params.fe_hosts:
            port = int(params.fe_http_port)
            if _port_alive('127.0.0.1', port):
                Logger.info('Doris FE HTTP port %s is reachable' % port)
                checked = True
            else:
                Logger.info('Doris FE HTTP port %s is not reachable (may run on another host)' % port)

        if params.be_hosts:
            port = int(params.be_webserver_port)
            if _port_alive('127.0.0.1', port):
                Logger.info('Doris BE web port %s is reachable' % port)
                checked = True
            else:
                Logger.info('Doris BE web port %s is not reachable (may run on another host)' % port)

        if not checked:
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    ServiceCheck().execute()
