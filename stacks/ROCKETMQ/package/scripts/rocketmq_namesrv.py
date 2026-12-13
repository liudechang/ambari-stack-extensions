#!/usr/bin/env python3
"""
Ambari command script for RocketMQ NameServer.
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


def _wait_port(host, port, timeout=60):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _port_alive(host, port):
            return True
        time.sleep(2)
    return False


class RocketmqNameServer(Script):

    def _prepare_dirs(self, params):
        Directory(params.log_dir, create_parents=True, owner=params.rocketmq_user,
                  group=params.rocketmq_user, mode=0o755)

    def _tune_jvm(self, params):
        runserver = os.path.join(params.rocketmq_bin_dir, 'runserver.sh')
        if not os.path.exists(runserver):
            raise Fail('RocketMQ runserver.sh not found: %s' % runserver)
        data = open(runserver).read()
        heap = '%sM' % params.namesrv_heap_size
        if '-Xms4g -Xmx4g' in data:
            data = data.replace('-Xms4g -Xmx4g', '-Xms%s -Xmx%s' % (heap, heap))
            data = data.replace('-Xmn2g', '-Xmn256m')
            open(runserver, 'w').write(data)
            Logger.info('Adjusted NameServer JVM heap to %s' % heap)

    def install(self, env):
        import params
        env.set_params(params)
        if not os.path.exists(os.path.join(params.rocketmq_bin_dir, 'mqnamesrv')):
            raise Fail('RocketMQ binaries not found at %s' % params.rocketmq_home)
        self._prepare_dirs(params)

    def configure(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self._prepare_dirs(params)
        self._tune_jvm(params)

    def _start_dashboard(self, params):
        if not params.dashboard_enabled:
            Logger.info('RocketMQ Dashboard disabled')
            return
        if not params.dashboard_jar or not os.path.exists(params.dashboard_jar):
            Logger.info('RocketMQ Dashboard jar not found under %s' % params.dashboard_home)
            return
        if _port_alive('127.0.0.1', params.dashboard_port):
            Logger.info('Dashboard already listening on %s' % params.dashboard_port)
            return
        cmd = ('export JAVA_HOME=%s && cd %s && nohup %s/bin/java -Xms256m -Xmx%sm '
               '-jar %s --server.port=%s --rocketmq.config.namesrvAddr=%s:%s '
               '--rocketmq.config.isVIPChannel=false > %s 2>&1 &'
               % (params.java_home, params.dashboard_home, params.java_home,
                  params.dashboard_heap_size, params.dashboard_jar,
                  params.dashboard_port, params.hostname, params.namesrv_port,
                  params.dashboard_log_file))
        Logger.info('Starting RocketMQ Dashboard on port %s' % params.dashboard_port)
        Execute(cmd, user=params.rocketmq_user, logoutput=True)
        if not _wait_port('127.0.0.1', params.dashboard_port, 120):
            Logger.warning('Dashboard failed to listen on %s (NameServer keeps running)'
                           % params.dashboard_port)

    def start(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self.configure(env)
        if _port_alive('127.0.0.1', params.namesrv_port):
            Logger.info('NameServer already listening on %s' % params.namesrv_port)
        else:
            cmd = ('export JAVA_HOME=%s && cd %s && '
                   'nohup sh bin/mqnamesrv > %s 2>&1 &'
                   % (params.java_home, params.rocketmq_home, params.namesrv_log_file))
            Logger.info('Starting RocketMQ NameServer')
            Execute(cmd, user=params.rocketmq_user, logoutput=True)
            if not _wait_port('127.0.0.1', params.namesrv_port, 60):
                raise Fail('NameServer failed to listen on port %s' % params.namesrv_port)
        self._start_dashboard(params)

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        cmd = ('export JAVA_HOME=%s && cd %s && sh bin/mqshutdown namesrv || true; '
               'pkill -f "[r]ocketmq-dashboard.*[.]jar" || true; '
               'pkill -f "NamesrvStartup" || true'
               % (params.java_home, params.rocketmq_home))
        Logger.info('Stopping RocketMQ NameServer and Dashboard')
        Execute(cmd, user=params.rocketmq_user, logoutput=True, ignore_failures=True)

    def status(self, env):
        import params
        if not _port_alive('127.0.0.1', params.namesrv_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    RocketmqNameServer().execute()
