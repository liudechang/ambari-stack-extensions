#!/usr/bin/env python3
"""
Ambari command script for Doris Frontend (FE).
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


class DorisFE(Script):

    def _prepare_dirs(self, params):
        for d in (params.fe_meta_dir, params.fe_log_dir):
            Directory(d, create_parents=True, owner=params.doris_user,
                      group=params.doris_user, mode=0o755)

    def _fe_conf(self, params):
        java_opts = (
            '-Dfile.encoding=UTF-8 -Xmx{heap}m -Xms{heap}m '
            '-XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath={log} '
            '-Xlog:gc*:{log}/fe.gc.log:time,uptime:filecount=10,filesize=50M'
        ).format(heap=params.fe_heap_size, log=params.fe_log_dir)
        lines = [
            'JAVA_HOME = %s' % params.fe_java_home,
            'JAVA_OPTS_FOR_JDK_17 = "%s"' % java_opts,
            'http_port = %s' % params.fe_http_port,
            'rpc_port = %s' % params.fe_rpc_port,
            'query_port = %s' % params.fe_query_port,
            'edit_log_port = %s' % params.fe_edit_log_port,
            'meta_dir = %s' % params.fe_meta_dir,
            'sys_log_dir = %s' % params.fe_log_dir,
            'log_dir = %s' % params.fe_log_dir,
            'priority_networks = %s' % params.fe_priority_networks,
        ]
        return '\n'.join(lines) + '\n'

    def install(self, env):
        import params
        env.set_params(params)
        start_script = os.path.join(params.fe_bin_dir, 'start_fe.sh')
        Logger.info('Checking Doris FE binaries: %s' % start_script)
        if not os.path.exists(start_script):
            raise Fail('Doris FE binaries not found at %s' % params.fe_bin_dir)
        self._prepare_dirs(params)

    def configure(self, env):
        import params
        env.set_params(params)
        self._prepare_dirs(params)
        conf_file = os.path.join(params.fe_conf_dir, 'fe.conf')
        Logger.info('Writing Doris FE config: %s' % conf_file)
        File(conf_file, content=self._fe_conf(params),
             owner=params.doris_user, group=params.doris_user, mode=0o644)

    def start(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self.configure(env)
        cmd = 'cd %s && export JAVA_HOME=%s && ./start_fe.sh --daemon' % (
            params.fe_bin_dir, params.fe_java_home)
        Logger.info('Starting Doris FE: %s' % cmd)
        Execute(cmd, user=params.doris_user, logoutput=True)

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        cmd = 'cd %s && ./stop_fe.sh' % params.fe_bin_dir
        Logger.info('Stopping Doris FE: %s' % cmd)
        Execute(cmd, user=params.doris_user, logoutput=True, ignore_failures=True)

    def status(self, env):
        import params
        env.set_params(params)
        if not _port_alive('127.0.0.1', params.fe_http_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    DorisFE().execute()
