#!/usr/bin/env python3
"""
Ambari service check for Kibana: query the status API.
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
        url = 'http://127.0.0.1:%s/api/status' % params.server_port
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            raise Fail('Kibana service check failed: %s' % e)
        level = ((data.get('status') or {}).get('overall') or {}).get('level', 'unknown')
        version = (data.get('version') or {}).get('number', 'unknown')
        Logger.info('Kibana %s status=%s' % (version, level))
        if str(level).lower() != 'available':
            raise Fail('Kibana status is %s' % level)


if __name__ == '__main__':
    ServiceCheck().execute()
