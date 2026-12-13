#!/usr/bin/env python3
"""
Ambari command script for Doris Backend (BE).
"""

import os
import socket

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


class DorisBE(Script):

    def _prepare_dirs(self, params):
        for d in (params.be_storage_root_path, params.be_log_dir):
            Directory(d, create_parents=True, owner=params.doris_user,
                      group=params.doris_user, mode=0o755)

    def _be_conf(self, params):
        lines = [
            'be_port = %s' % params.be_port,
            'webserver_port = %s' % params.be_webserver_port,
            'heartbeat_service_port = %s' % params.be_heartbeat_service_port,
            'brpc_port = %s' % params.be_brpc_port,
            'storage_root_path = %s' % params.be_storage_root_path,
            'sys_log_dir = %s' % params.be_log_dir,
            'log_dir = %s' % params.be_log_dir,
            'mem_limit = %s' % params.be_mem_limit,
            'priority_networks = %s' % params.be_priority_networks,
        ]
        return '\n'.join(lines) + '\n'

    def install(self, env):
        import params
        env.set_params(params)
        start_script = os.path.join(params.be_bin_dir, 'start_be.sh')
        Logger.info('Checking Doris BE binaries: %s' % start_script)
        if not os.path.exists(start_script):
            raise Fail('Doris BE binaries not found at %s' % params.be_bin_dir)
        self._prepare_dirs(params)

    def configure(self, env):
        import params
        env.set_params(params)
        self._prepare_dirs(params)
        conf_file = os.path.join(params.be_conf_dir, 'be.conf')
        Logger.info('Writing Doris BE config: %s' % conf_file)
        File(conf_file, content=self._be_conf(params),
             owner=params.doris_user, group=params.doris_user, mode=0o644)

    def start(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self.configure(env)
        cmd = 'cd %s && ./start_be.sh --daemon' % params.be_bin_dir
        Logger.info('Starting Doris BE: %s' % cmd)
        Execute(cmd, user=params.doris_user, logoutput=True)

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        cmd = 'cd %s && ./stop_be.sh' % params.be_bin_dir
        Logger.info('Stopping Doris BE: %s' % cmd)
        Execute(cmd, user=params.doris_user, logoutput=True, ignore_failures=True)

    def status(self, env):
        import params
        env.set_params(params)
        if not _port_alive('127.0.0.1', params.be_webserver_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    DorisBE().execute()
