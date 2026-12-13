#!/usr/bin/env python3
"""
Ambari service check for Logstash: query the monitoring API root.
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
        url = 'http://127.0.0.1:%s/' % params.api_port
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            raise Fail('Logstash service check failed: %s' % e)
        version = data.get('version', 'unknown')
        status = data.get('status', 'unknown')
        Logger.info('Logstash %s status=%s' % (version, status))
        if str(status).lower() not in ('green', 'yellow'):
            raise Fail('Logstash status is %s' % status)


if __name__ == '__main__':
    ServiceCheck().execute()
