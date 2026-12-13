#!/usr/bin/env python3
"""
Ambari command script for Kibana.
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


def _wait_port(host, port, timeout=240):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _port_alive(host, port):
            return True
        time.sleep(3)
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


class KibanaServer(Script):

    def _prepare_user(self, params):
        Execute('id -u %s >/dev/null 2>&1 || useradd -r -s /bin/bash %s'
                % (params.kibana_user, params.kibana_user), logoutput=True)

    def _prepare_dirs(self, params):
        for d in (params.data_dir, params.log_dir, params.pid_dir):
            Directory(d, create_parents=True, owner=params.kibana_user,
                      group=params.kibana_user, mode=0o755)
        Directory(os.path.join(params.kibana_home, 'config'), create_parents=True,
                  owner=params.kibana_user, group=params.kibana_user, mode=0o755)

    def _write_config(self, params):
        hosts = ','.join('"%s"' % h.strip() for h in params.elasticsearch_hosts.split(',') if h.strip())
        content = '\n'.join([
            'server.port: %s' % params.server_port,
            'server.host: "%s"' % params.server_host,
            'server.name: "%s"' % params.server_name,
            'i18n.locale: "%s"' % params.i18n_locale,
            'elasticsearch.hosts: [%s]' % hosts,
            'elasticsearch.username: "%s"' % params.elasticsearch_username,
            'elasticsearch.password: "%s"' % params.elasticsearch_password,
            'path.data: %s' % params.data_dir,
            'xpack.encryptedSavedObjects.encryptionKey: "%s"' % params.encrypted_saved_objects_key,
            'xpack.security.encryptionKey: "%s"' % params.security_encryption_key,
            'xpack.reporting.encryptionKey: "%s"' % params.reporting_encryption_key,
            '',
        ])
        File(params.config_yml, content=content,
             owner=params.kibana_user, group=params.kibana_user, mode=0o644)
        File(params.node_options, content='--max-old-space-size=%s\n' % params.heap_size,
             owner=params.kibana_user, group=params.kibana_user, mode=0o644)

    def install(self, env):
        import params
        env.set_params(params)
        if not os.path.exists(params.bin_kibana):
            raise Fail('Kibana binaries not found at %s' % params.kibana_home)
        self.configure(env)
        Execute('chown -R %s:%s %s' % (params.kibana_user, params.kibana_user,
                                       params.kibana_home), logoutput=True)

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
        if _port_alive('127.0.0.1', params.server_port):
            Logger.info('Kibana already listening on %s' % params.server_port)
            return
        if os.path.exists(params.pid_file):
            try:
                os.remove(params.pid_file)
            except OSError:
                pass
        cmd = ("su -s /bin/bash %s -c 'cd %s && nohup %s > %s/kibana.out 2>&1 & echo $! > %s'"
               % (params.kibana_user, params.kibana_home, params.bin_kibana,
                  params.log_dir, params.pid_file))
        Logger.info('Starting Kibana')
        Execute(cmd, user='root', logoutput=True)
        if not _wait_port('127.0.0.1', params.server_port, 240):
            raise Fail('Kibana failed to listen on port %s; check %s'
                       % (params.server_port, os.path.join(params.log_dir, 'kibana.out')))

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        pid = _read_pid(params.pid_file)
        if pid and _pid_alive(pid):
            Logger.info('Stopping Kibana (pid %s)' % pid)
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
        # 回退：pid 文件可能缺失或指向包装进程，按进程特征终止
        Execute("pgrep -f '[s]rc/cli/kibana' | xargs -r kill",
                user='root', ignore_failures=True, logoutput=True)
        for _ in range(30):
            if not _port_alive('127.0.0.1', params.server_port):
                break
            time.sleep(2)
        if _port_alive('127.0.0.1', params.server_port):
            Execute("pgrep -f '[s]rc/cli/kibana' | xargs -r kill -9",
                    user='root', ignore_failures=True, logoutput=True)
        try:
            if os.path.exists(params.pid_file):
                os.remove(params.pid_file)
        except OSError:
            pass

    def status(self, env):
        import params
        if not _port_alive('127.0.0.1', params.server_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    KibanaServer().execute()
