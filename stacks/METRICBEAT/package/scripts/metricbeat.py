#!/usr/bin/env python3
"""
Ambari command script for Metricbeat.
"""

import os
import subprocess
import time

from resource_management.core.exceptions import ComponentIsNotRunning, Fail
from resource_management.core.logger import Logger
from resource_management.core.resources.system import Directory, Execute, File
from resource_management.libraries.script.script import Script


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


def _running():
    try:
        rc = subprocess.call("pgrep -f '[m]etricbeat -c' >/dev/null 2>&1", shell=True)
        return rc == 0
    except Exception:
        return False


class Metricbeat(Script):

    def _prepare_user(self, params):
        Execute('id -u %s >/dev/null 2>&1 || useradd -r -s /bin/bash %s'
                % (params.metricbeat_user, params.metricbeat_user), logoutput=True)

    def _prepare_dirs(self, params):
        for d in (params.log_dir, params.pid_dir, params.data_dir):
            Directory(d, create_parents=True, owner=params.metricbeat_user,
                      group=params.metricbeat_user, mode=0o755)

    def _write_config(self, params):
        lines = [
            'metricbeat.modules:',
            '  - module: system',
            '    metricsets:',
            '      - cpu',
            '      - memory',
            '      - network',
            '      - load',
            '      - process',
            '      - process_summary',
            '      - socket_summary',
            '      - filesystem',
            '      - fsstat',
            '      - uptime',
            '    period: %s' % params.period,
            "    processes: ['.*']",
            '    cpu.metrics: ["percentages", "normalized_percentages"]',
        ]
        if params.hostname == params.stack_monitoring_host:
            lines += [
                '  - module: elasticsearch',
                '    metricsets: ["node_stats", "cluster_stats", "index"]',
                '    period: 10s',
                '    hosts: ["%s"]' % params.elasticsearch_hosts,
                '    username: "%s"' % params.monitoring_username,
                '    password: "%s"' % params.monitoring_password,
                '    xpack.enabled: true',
                '  - module: kibana',
                '    metricsets: ["status", "stats"]',
                '    period: 10s',
                '    hosts: ["%s"]' % params.kibana_host,
                '    username: "%s"' % params.monitoring_username,
                '    password: "%s"' % params.monitoring_password,
                '    xpack.enabled: true',
                '  - module: logstash',
                '    metricsets: ["node", "node_stats"]',
                '    period: 10s',
                '    hosts: ["http://ambari-node3.example.com:9600"]',
                '    username: "%s"' % params.monitoring_username,
                '    password: "%s"' % params.monitoring_password,
                '    xpack.enabled: true',
            ]
        lines += [
            '',
            'output.elasticsearch:',
            '  hosts: ["%s"]' % params.elasticsearch_hosts,
            '  username: "%s"' % params.elasticsearch_username,
            '  password: "%s"' % params.elasticsearch_password,
            '',
            'setup.kibana:',
            '  host: "%s"' % params.kibana_host,
            '',
            'path.data: %s' % params.data_dir,
            'path.logs: %s' % params.log_dir,
            '',
        ]
        File(params.config_yml, content='\n'.join(lines),
             owner=params.metricbeat_user, group=params.metricbeat_user, mode=0o644)

    def install(self, env):
        import params
        env.set_params(params)
        if not os.path.exists(params.bin_metricbeat):
            raise Fail('Metricbeat binaries not found at %s' % params.metricbeat_home)
        self.configure(env)
        Execute('chown -R %s:%s %s' % (params.metricbeat_user, params.metricbeat_user,
                                       params.metricbeat_home), logoutput=True)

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
        if _running():
            Logger.info('Metricbeat already running')
            return
        if os.path.exists(params.pid_file):
            try:
                os.remove(params.pid_file)
            except OSError:
                pass
        cmd = ("su -s /bin/bash %s -c 'cd %s && nohup %s -c %s -e "
               "> %s/metricbeat.out 2>&1 & echo $! > %s'"
               % (params.metricbeat_user, params.metricbeat_home, params.bin_metricbeat,
                  params.config_yml, params.log_dir, params.pid_file))
        Logger.info('Starting Metricbeat')
        Execute(cmd, user='root', logoutput=True)
        time.sleep(8)
        if not _running():
            raise Fail('Metricbeat failed to start; check %s'
                       % os.path.join(params.log_dir, 'metricbeat.out'))

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        pid = _read_pid(params.pid_file)
        if pid and _pid_alive(pid):
            Logger.info('Stopping Metricbeat (pid %s)' % pid)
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
        Execute("pgrep -f '[m]etricbeat -c' | xargs -r kill",
                user='root', ignore_failures=True, logoutput=True)
        try:
            if os.path.exists(params.pid_file):
                os.remove(params.pid_file)
        except OSError:
            pass

    def status(self, env):
        import params
        if not _running():
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    Metricbeat().execute()
