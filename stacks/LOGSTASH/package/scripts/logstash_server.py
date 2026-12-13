#!/usr/bin/env python3
"""
Ambari command script for Logstash.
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


def _wait_port(host, port, timeout=300):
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


class LogstashServer(Script):

    def _prepare_user(self, params):
        Execute('id -u %s >/dev/null 2>&1 || useradd -r -s /bin/bash %s'
                % (params.logstash_user, params.logstash_user), logoutput=True)

    def _prepare_dirs(self, params):
        for d in (params.data_dir, params.log_dir, params.pid_dir):
            Directory(d, create_parents=True, owner=params.logstash_user,
                      group=params.logstash_user, mode=0o755)
        Directory(os.path.join(params.logstash_home, 'config'), create_parents=True,
                  owner=params.logstash_user, group=params.logstash_user, mode=0o755)

    def _write_config(self, params):
        config_content = '\n'.join([
            'api.http.host: "0.0.0.0"',
            'api.http.port: %s' % params.api_port,
            'path.data: %s' % params.data_dir,
            'path.logs: %s' % params.log_dir,
            'pipeline.workers: %s' % params.pipeline_workers,
            'pipeline.batch.size: 125',
            '',
        ])
        File(params.config_yml, content=config_content,
             owner=params.logstash_user, group=params.logstash_user, mode=0o644)

        hosts = ', '.join('"%s"' % h.strip() for h in params.elasticsearch_hosts.split(',') if h.strip())
        output_lines = [
            'output {',
            '  elasticsearch {',
            '    hosts => [%s]' % hosts,
            '    index => "logstash-%{+YYYY.MM.dd}"',
        ]
        if params.elasticsearch_username:
            output_lines += [
                '    user => "%s"' % params.elasticsearch_username,
                '    password => "%s"' % params.elasticsearch_password,
            ]
        output_lines += [
            '  }',
            '  stdout { codec => rubydebug }',
            '}',
            '',
        ]
        pipeline_content = '\n'.join([
            'input {',
            '  beats {',
            '    port => %s' % params.beats_port,
            '  }',
            '  tcp {',
            '    port => %s' % params.tcp_port,
            '    codec => json_lines',
            '  }',
            '}',
            '',
        ] + output_lines)
        File(params.pipeline_conf, content=pipeline_content,
             owner=params.logstash_user, group=params.logstash_user, mode=0o644)

        File(params.jvm_options,
             content='-Xms%sm\n-Xmx%sm\n' % (params.heap_size, params.heap_size),
             owner=params.logstash_user, group=params.logstash_user, mode=0o644)

    def install(self, env):
        import params
        env.set_params(params)
        if not os.path.exists(params.bin_logstash):
            raise Fail('Logstash binaries not found at %s' % params.logstash_home)
        self.configure(env)
        Execute('chown -R %s:%s %s' % (params.logstash_user, params.logstash_user,
                                       params.logstash_home), logoutput=True)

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
        if _port_alive('127.0.0.1', params.api_port):
            Logger.info('Logstash already listening on %s' % params.api_port)
            return
        if os.path.exists(params.pid_file):
            try:
                os.remove(params.pid_file)
            except OSError:
                pass
        cmd = ("su -s /bin/bash %s -c 'cd %s && nohup %s -f %s --path.settings %s "
               "> %s/logstash.out 2>&1 & echo $! > %s'"
               % (params.logstash_user, params.logstash_home, params.bin_logstash,
                  params.pipeline_conf, os.path.join(params.logstash_home, 'config'),
                  params.log_dir, params.pid_file))
        Logger.info('Starting Logstash')
        Execute(cmd, user='root', logoutput=True)
        if not _wait_port('127.0.0.1', params.api_port, 300):
            raise Fail('Logstash failed to listen on port %s; check %s'
                       % (params.api_port, os.path.join(params.log_dir, 'logstash.out')))
        Execute("pgrep -f '[o]rg.logstash.Logstash' | head -1 > %s" % params.pid_file,
                user='root', ignore_failures=True, logoutput=True)

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        pid = _read_pid(params.pid_file)
        if pid and _pid_alive(pid):
            Logger.info('Stopping Logstash (pid %s)' % pid)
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
        # 回退：pid 文件可能缺失或指向包装进程，按进程特征终止
        Execute("pgrep -f '[o]rg.logstash.Logstash' | xargs -r kill",
                user='root', ignore_failures=True, logoutput=True)
        for _ in range(30):
            if not _port_alive('127.0.0.1', params.api_port):
                break
            time.sleep(2)
        if _port_alive('127.0.0.1', params.api_port):
            Execute("pgrep -f '[o]rg.logstash.Logstash' | xargs -r kill -9",
                    user='root', ignore_failures=True, logoutput=True)
        try:
            if os.path.exists(params.pid_file):
                os.remove(params.pid_file)
        except OSError:
            pass

    def status(self, env):
        import params
        if not _port_alive('127.0.0.1', params.api_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    LogstashServer().execute()
