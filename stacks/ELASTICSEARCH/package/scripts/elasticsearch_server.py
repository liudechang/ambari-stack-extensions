#!/usr/bin/env python3
"""
Ambari command script for Elasticsearch.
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


class ElasticsearchServer(Script):

    def _prepare_user(self, params):
        Execute('id -u %s >/dev/null 2>&1 || useradd -r -s /bin/bash %s'
                % (params.elasticsearch_user, params.elasticsearch_user),
                logoutput=True)

    def _prepare_dirs(self, params):
        for d in (params.data_dir, params.log_dir, params.pid_dir):
            Directory(d, create_parents=True, owner=params.elasticsearch_user,
                      group=params.elasticsearch_user, mode=0o755)
        Directory(os.path.join(params.elasticsearch_home, 'config'),
                  create_parents=True, owner=params.elasticsearch_user,
                  group=params.elasticsearch_user, mode=0o755)
        Directory(os.path.dirname(params.heap_options), create_parents=True,
                  owner=params.elasticsearch_user, group=params.elasticsearch_user,
                  mode=0o755)

    def _write_config(self, params):
        content = '\n'.join([
            'cluster.name: %s' % params.cluster_name,
            'node.name: %s' % params.node_name,
            'path.data: %s' % params.data_dir,
            'path.logs: %s' % params.log_dir,
            'path.repo: ["%s"]' % params.snapshot_repo_path,
            'network.host: %s' % params.network_host,
            'http.port: %s' % params.http_port,
            'transport.port: %s' % params.transport_port,
            'discovery.type: %s' % params.discovery_type,
            'xpack.security.enabled: %s' % ('true' if params.xpack_security_enabled else 'false'),
            'xpack.security.http.ssl.enabled: %s' % ('true' if params.xpack_security_http_ssl_enabled else 'false'),
            'xpack.security.transport.ssl.enabled: false',
            'xpack.ml.enabled: %s' % ('true' if params.xpack_ml_enabled else 'false'),
            'bootstrap.memory_lock: %s' % ('true' if params.bootstrap_memory_lock else 'false'),
            'http.cors.enabled: %s' % ('true' if params.http_cors_enabled else 'false'),
            'http.cors.allow-origin: "%s"' % params.http_cors_allow_origin,
            'http.cors.allow-methods: OPTIONS, HEAD, GET, POST, PUT, DELETE',
            'http.cors.allow-headers: X-Requested-With, Content-Type, Content-Length, Authorization',
            '',
        ])
        File(params.config_yml, content=content,
             owner='root', group='root', mode=0o644)
        heap = '%sm' % params.heap_size
        File(params.heap_options, content='-Xms%s\n-Xmx%s\n' % (heap, heap),
             owner='root', group='root', mode=0o644)

    def install(self, env):
        import params
        env.set_params(params)
        if not os.path.exists(params.bin_elasticsearch):
            raise Fail('Elasticsearch binaries not found at %s' % params.elasticsearch_home)
        self.configure(env)
        Execute('chown -R %s:%s %s'
                % (params.elasticsearch_user, params.elasticsearch_user,
                   params.elasticsearch_home), logoutput=True)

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
        if _port_alive('127.0.0.1', params.http_port):
            Logger.info('Elasticsearch already listening on %s' % params.http_port)
            return
        if os.path.exists(params.pid_file):
            try:
                os.remove(params.pid_file)
            except OSError:
                pass
        cmd = ('su -s /bin/bash %s -c "cd %s && %s -d -p %s"'
               % (params.elasticsearch_user, params.elasticsearch_home,
                  params.bin_elasticsearch, params.pid_file))
        Logger.info('Starting Elasticsearch')
        Execute(cmd, user='root', logoutput=True)
        if not _wait_port('127.0.0.1', params.http_port, 240):
            raise Fail('Elasticsearch failed to listen on port %s; check %s'
                       % (params.http_port,
                          os.path.join(params.log_dir, 'elasticsearch.log')))

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        pid = _read_pid(params.pid_file)
        if pid and _pid_alive(pid):
            Logger.info('Stopping Elasticsearch (pid %s)' % pid)
            try:
                os.kill(pid, 15)
            except OSError:
                pass
            for _ in range(60):
                if not _pid_alive(pid):
                    break
                time.sleep(2)
            if _pid_alive(pid):
                try:
                    os.kill(pid, 9)
                except OSError:
                    pass
        try:
            if os.path.exists(params.pid_file):
                os.remove(params.pid_file)
        except OSError:
            pass

    def status(self, env):
        import params
        if not _port_alive('127.0.0.1', params.http_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    ElasticsearchServer().execute()
