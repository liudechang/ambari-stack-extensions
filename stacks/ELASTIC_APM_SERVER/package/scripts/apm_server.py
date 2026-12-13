#!/usr/bin/env python3
"""
Ambari command script for Elastic APM Server.
"""

import os
import socket
import time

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


def _wait_port(host, port, timeout=120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _port_alive(host, port):
            return True
        time.sleep(2)
    return False


def _read_pid(path):
    try:
        with open(path) as f:
            return int(f.read().strip())
    except Exception:
        return None


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except Exception:
        return False


class ApmServer(Script):

    def _prepare_user(self, params):
        Execute('id -u %s >/dev/null 2>&1 || useradd -r -s /bin/bash %s'
                % (params.apm_server_user, params.apm_server_user), logoutput=True)

    def _prepare_dirs(self, params):
        for d in (params.log_dir, params.pid_dir):
            Directory(d, create_parents=True, owner=params.apm_server_user,
                      group=params.apm_server_user, mode=0o755)

    def _write_config(self, params):
        content = '\n'.join([
            'apm-server:',
            '  host: "%s:%s"' % (params.listen_host, params.listen_port),
            '',
            'output.elasticsearch:',
            '  hosts: ["%s"]' % params.elasticsearch_hosts,
            '  username: "%s"' % params.elasticsearch_username,
            '  password: "%s"' % params.elasticsearch_password,
            '',
            'kibana:',
            '  host: "%s"' % params.kibana_host,
            '  username: "%s"' % params.kibana_username,
            '  password: "%s"' % params.kibana_password,
            '',
        ])
        File(params.config_yml, content=content,
             owner=params.apm_server_user, group=params.apm_server_user, mode=0o644)

    def install(self, env):
        import params
        env.set_params(params)
        if not os.path.exists(params.bin_apm_server):
            raise Fail('APM Server binaries not found at %s' % params.apm_server_home)
        self.configure(env)
        Execute('chown -R %s:%s %s' % (params.apm_server_user, params.apm_server_user,
                                       params.apm_server_home), logoutput=True)

    def configure(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self._prepare_user(params)
        self._prepare_dirs(params)
        self._write_config(params)

    def start(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self.configure(env)
        if _port_alive('127.0.0.1', params.listen_port):
            Logger.info('APM Server already listening on %s' % params.listen_port)
            return
        if os.path.exists(params.pid_file):
            try:
                os.remove(params.pid_file)
            except OSError:
                pass
        cmd = ("su -s /bin/bash %s -c 'cd %s && nohup %s -c %s "
               "> %s/apm-server.out 2>&1 & echo $! > %s'"
               % (params.apm_server_user, params.apm_server_home, params.bin_apm_server,
                  params.config_yml, params.log_dir, params.pid_file))
        Logger.info('Starting Elastic APM Server')
        Execute(cmd, user='root', logoutput=True)
        if not _wait_port('127.0.0.1', params.listen_port, 120):
            raise Fail('APM Server failed to listen on port %s; check %s'
                       % (params.listen_port, os.path.join(params.log_dir, 'apm-server.out')))

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        pid = _read_pid(params.pid_file)
        if pid and _pid_alive(pid):
            Logger.info('Stopping APM Server (pid %s)' % pid)
            try:
                os.kill(pid, 15)
            except OSError:
                pass
            for _ in range(30):
                if not _pid_alive(pid):
                    break
                time.sleep(2)
            if _pid_alive(pid):
                try:
                    os.kill(pid, 9)
                except OSError:
                    pass
        Execute("pgrep -f '[a]pm-server' | xargs -r kill",
                user='root', ignore_failures=True, logoutput=True)
        for _ in range(30):
            if not _port_alive('127.0.0.1', params.listen_port):
                break
            time.sleep(2)
        try:
            if os.path.exists(params.pid_file):
                os.remove(params.pid_file)
        except OSError:
            pass

    def status(self, env):
        import params
        if not _port_alive('127.0.0.1', params.listen_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    ApmServer().execute()
