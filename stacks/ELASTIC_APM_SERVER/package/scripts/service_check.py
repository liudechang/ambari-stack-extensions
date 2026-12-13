#!/usr/bin/env python3
"""
Ambari service check for Elastic APM Server: query the root endpoint.
"""

import json
import urllib.request

from resource_management.core.exceptions import Fail
from resource_management.core.logger import Logger
from resource_management.libraries.script.script import Script

import params


class ServiceCheck(Script):

    def service_check(self, env):
        env.set_params(params)
        url = 'http://127.0.0.1:%s/' % params.listen_port
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            raise Fail('APM Server service check failed: %s' % e)
        version = data.get('version', 'unknown')
        Logger.info('APM Server %s is reachable' % version)


if __name__ == '__main__':
    ServiceCheck().execute()
