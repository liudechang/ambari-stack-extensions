#!/usr/bin/env python3
"""
Ambari service check for Elasticsearch: query the root REST endpoint.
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
        url = 'http://127.0.0.1:%s/' % params.http_port
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = json.loads(resp.read().decode('utf-8'))
        except Exception as e:
            raise Fail('Elasticsearch service check failed: %s' % e)
        version = (data.get('version') or {}).get('number', 'unknown')
        cluster = data.get('cluster_name', 'unknown')
        Logger.info('Elasticsearch %s (cluster %s) is reachable' % (version, cluster))


if __name__ == '__main__':
    ServiceCheck().execute()
