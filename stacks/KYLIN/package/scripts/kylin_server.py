#!/usr/bin/env python3
"""
Ambari command script for Kylin Server.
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
        time.sleep(5)
    return False


class KylinServer(Script):

    def _prepare_dirs(self, params):
        Directory(params.kylin_log_dir, create_parents=True, owner=params.kylin_user,
                  group=params.kylin_user, mode=0o755)

    def _write_setenv(self, params):
        heap = str(params.kylin_heap_size)
        xms = str(max(1024, int(int(heap) / 2)))
        content = '\n'.join([
            '#!/bin/bash',
            'export JAVA_HOME=%s' % params.java_home,
            'export HADOOP_CONF_DIR=%s' % params.hadoop_conf_dir,
            'export SPARK_HOME=%s' % params.spark_home,
            'export KYLIN_JVM_SETTINGS="-server -Xms%sm -Xmx%sm -XX:+UseG1GC '
            '-XX:MaxGCPauseMillis=200 -XX:G1HeapRegionSize=16m '
            '-XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=%s '
            '-Xloggc:%s/kylin.gc.%%p -XX:+UseGCLogFileRotation '
            '-XX:NumberOfGCLogFiles=10 -XX:GCLogFileSize=64M"' % (xms, heap, params.kylin_log_dir, params.kylin_log_dir),
            '',
        ])
        File(params.kylin_setenv, content=content,
             owner=params.kylin_user, group=params.kylin_user, mode=0o644)

    def _upsert_props(self, params):
        path = params.kylin_conf
        props = {
            'server.port': params.server_port,
            'kylin.server.mode': params.server_mode,
            'kylin.env.zookeeper-connect-string': params.zk_connect_string,
            'kylin.metadata.url': params.metadata_url,
            'kylin.env.hdfs-working-dir': params.hdfs_working_dir,
        }
        lines = []
        if os.path.exists(path):
            lines = open(path).read().splitlines()
        out = []
        used = {}
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith('#') and '=' in stripped:
                key = stripped.split('=', 1)[0].strip()
                if key in props:
                    out.append('%s=%s' % (key, props[key]))
                    used[key] = True
                    continue
            out.append(line)
        for key, value in props.items():
            if key not in used:
                out.append('%s=%s' % (key, value))
        File(path, content='\n'.join(out) + '\n',
             owner=params.kylin_user, group=params.kylin_user, mode=0o644)

    def _silence_replay_logger(self, params):
        path = params.kylin_server_log4j
        if not os.path.exists(path):
            return
        data = open(path).read()
        if 'org.apache.kylin.common.persistence.transaction" level="OFF"' in data:
            return
        if '<Loggers>' in data:
            data = data.replace(
                '<Loggers>',
                '<Loggers>\n        <Logger name="org.apache.kylin.common.persistence.transaction" level="OFF"/>',
                1)
            File(path, content=data, owner=params.kylin_user,
                 group=params.kylin_user, mode=0o644)

    def install(self, env):
        import params
        env.set_params(params)
        if not os.path.exists(os.path.join(params.kylin_bin_dir, 'kylin.sh')):
            raise Fail('Kylin binaries not found at %s' % params.kylin_home)
        self._prepare_dirs(params)

    def configure(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self._prepare_dirs(params)
        self._write_setenv(params)
        self._upsert_props(params)
        self._silence_replay_logger(params)

    def start(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        self.configure(env)
        if _port_alive('127.0.0.1', params.server_port):
            Logger.info('Kylin already listening on %s' % params.server_port)
            return
        cmd = ('export JAVA_HOME=%s && cd %s && '
               'bash bin/kylin.sh -DskipCheck start' % (params.java_home, params.kylin_home))
        Logger.info('Starting Kylin Server')
        Execute(cmd, user=params.kylin_user, logoutput=True)
        if not _wait_port('127.0.0.1', params.server_port, 240):
            raise Fail('Kylin failed to listen on port %s' % params.server_port)

    def stop(self, env, upgrade_type=None):
        import params
        env.set_params(params)
        cmd = ('export JAVA_HOME=%s && cd %s && bash bin/kylin.sh stop || true; '
               'for p in $(pgrep -f "newten.jar" || true); do kill $p || true; done'
               % (params.java_home, params.kylin_home))
        Logger.info('Stopping Kylin Server')
        Execute(cmd, user=params.kylin_user, logoutput=True, ignore_failures=True)

    def status(self, env):
        import params
        if not _port_alive('127.0.0.1', params.server_port):
            raise ComponentIsNotRunning()


if __name__ == '__main__':
    KylinServer().execute()
