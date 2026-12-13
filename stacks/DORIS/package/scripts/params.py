#!/usr/bin/env python3
"""
Parameters for the Doris service (FE + BE).

Configuration values are read from the cluster configuration when available;
otherwise the defaults below are used. This makes the service work even when
the Ambari cluster-level configuration mapping has not been created for DORIS
(e.g. when the service was added through the REST API instead of the wizard).
"""

import os

from resource_management.libraries.script.script import Script

config = Script.get_config()


def _conf(type_name, key, default):
    """Read a configuration value, falling back to a default."""
    try:
        section = config['configurations'].get(type_name)
        if not section or section.__class__.__name__ == 'UnknownConfiguration':
            return default
        value = section.get(key)
        if value is None or value.__class__.__name__ == 'UnknownConfiguration':
            return default
        return value
    except Exception:
        return default


# ---- common ----
doris_home = _conf('doris-env', 'doris_home', '/data/doris/apache-doris-4.1.5-bin-x64')
doris_user = _conf('doris-env', 'doris_user', 'root')

fe_dir = os.path.join(str(doris_home), 'fe')
be_dir = os.path.join(str(doris_home), 'be')
fe_bin_dir = os.path.join(fe_dir, 'bin')
be_bin_dir = os.path.join(be_dir, 'bin')
fe_conf_dir = os.path.join(fe_dir, 'conf')
be_conf_dir = os.path.join(be_dir, 'conf')
fe_pid_file = os.path.join(fe_bin_dir, 'fe.pid')
be_pid_file = os.path.join(be_bin_dir, 'be.pid')

# ---- env config ----
fe_java_home = _conf('doris-env', 'fe_java_home', '/usr/lib/jvm/java-17-openjdk')
fe_heap_size = _conf('doris-env', 'fe_heap_size', '2048')
be_mem_limit = _conf('doris-env', 'be_mem_limit', '2G')
fe_meta_dir = _conf('doris-env', 'fe_meta_dir', '/data/doris/fe-meta')
fe_log_dir = _conf('doris-env', 'fe_log_dir', '/data/doris/log/fe')
be_storage_root_path = _conf('doris-env', 'be_storage_root_path', '/data/doris/be-storage')
be_log_dir = _conf('doris-env', 'be_log_dir', '/data/doris/log/be')

# ---- cluster hosts ----
try:
    fe_hosts = config.get('clusterHostInfo', {}).get('doris_fe_hosts', []) or []
except Exception:
    fe_hosts = []
try:
    be_hosts = config.get('clusterHostInfo', {}).get('doris_be_hosts', []) or []
except Exception:
    be_hosts = []

# ---- fe config ----
fe_http_port = _conf('fe', 'http_port', '8030')
fe_rpc_port = _conf('fe', 'rpc_port', '9020')
fe_query_port = _conf('fe', 'query_port', '9030')
fe_edit_log_port = _conf('fe', 'edit_log_port', '9010')
fe_priority_networks = _conf('fe', 'priority_networks', '192.0.2.0/24')

# ---- be config ----
be_port = _conf('be', 'be_port', '9060')
be_webserver_port = _conf('be', 'webserver_port', '18040')
be_heartbeat_service_port = _conf('be', 'heartbeat_service_port', '9050')
be_brpc_port = _conf('be', 'brpc_port', '8060')
be_priority_networks = _conf('be', 'priority_networks', '192.0.2.0/24')
