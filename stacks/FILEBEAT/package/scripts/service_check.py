#!/usr/bin/env python3
"""
Ambari service check for Filebeat: validate the configuration.
"""

from resource_management.core.exceptions import Fail
from resource_management.core.logger import Logger
from resource_management.libraries.script.script import Script

import params


class ServiceCheck(Script):

    def service_check(self, env):
        env.set_params(params)
        cmd = ("su -s /bin/bash %s -c 'cd %s && %s test config -c %s'"
               % (params.run_as_user, params.filebeat_home,
                  params.bin_filebeat, params.config_yml))
        try:
            from resource_management.core.resources.system import Execute
            Execute(cmd, user='root', logoutput=True)
        except Exception as e:
            raise Fail('Filebeat config check failed: %s' % e)
        Logger.info('Filebeat config check passed')
