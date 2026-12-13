# Metricbeat 9.2.3 — Ambari 服务定义

本目录是 Metricbeat 的 Ambari stack service definition，**不包含二进制安装包**。

- Ambari 服务名：`METRICBEAT`
- 版本：**9.2.3**（与 Elastic Stack 一致）
- 组件：`METRICBEAT`（SLAVE，ALL）：node1 / node2 / node3
- 运行用户：`metricbeat`
- 采集：system 模块（cpu、memory、network、disk、filesystem、load、process 等），
  周期 10s
- 输出：Elasticsearch `http://ambari-node2.example.com:9200`
- 用途：为 Kibana Observability → Infrastructure / Hosts 提供三节点主机指标
- 部署记录：[`ambari/build/METRICBEAT-DEPLOY.md`](../../build/METRICBEAT-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Metricbeat（linux-x86_64） | 9.2.3 | 约 75 MB | <https://artifacts.elastic.co/downloads/beats/metricbeat/metricbeat-9.2.3-linux-x86_64.tar.gz> | `/data/metricbeat/metricbeat-9.2.3-linux-x86_64.tar.gz` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/METRICBEAT/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/METRICBEAT/` |

> 华为云/清华等国内镜像未同步 beats 9.2.3 的 tar.gz/RPM，使用官方源
> （单连接较慢，可分段并行下载后 `cat` 合并）。

下载与解压（每个节点）：

```bash
mkdir -p /data/metricbeat && cd /data/metricbeat
curl -fL --retry 3 -O https://artifacts.elastic.co/downloads/beats/metricbeat/metricbeat-9.2.3-linux-x86_64.tar.gz
tar xzf metricbeat-9.2.3-linux-x86_64.tar.gz
```

## 部署摘要

1. 在 node1 下载后分发到 node2/node3，三节点解压到
   `/data/metricbeat/metricbeat-9.2.3-linux-x86_64`。
2. 脚本创建 `metricbeat` 用户与日志/PID/数据目录，生成 `metricbeat.yml`：

```yaml
metricbeat.modules:
  - module: system
    metricsets: [cpu, memory, network, disk, filesystem, load, process, process_summary, uptime]
    period: 10s
    processes: ['.*']
output.elasticsearch:
  hosts: ["http://ambari-node2.example.com:9200"]
setup.kibana:
  host: "http://ambari-node2.example.com:5601"
```

3. 通过 Ambari REST 注册：创建服务 → `METRICBEAT` 组件 → 分配三台主机 →
   提交配置 → INSTALL → STARTED。
4. 验证：

```bash
curl -s 'http://192.0.2.12:9200/_cat/indices/metricbeat*?format=json'
```

Kibana：**Observability → Infrastructure / Hosts** 可看到 node1/node2/node3 的
CPU、内存、磁盘、网络指标。

Ambari UI：

- 摘要“服务指标”：Metricbeat 节点数、主机 CPU、主机内存、主机磁盘
- 指标页：4 个 GRAPH（CPU/内存/磁盘/网络）
- 热力图页：5 个 HEATMAP
- widget/layout：`METRICBEAT_SUMMARY`、`METRICBEAT_HEATMAPS`

## Security（ES 启用后）

- 输出：`beats_writer` / `CHANGE_ME`（写 `metricbeat-*`、`heartbeat-*`、`.monitoring-*`）
- Stack Monitoring xpack 模块（仅 `stack_monitoring_host`，默认 node1）：`stack_monitor` /
  `CHANGE_ME`，用于采集 ES/Kibana/Logstash 指标
- 配置项：`metricbeat-site/{elasticsearch_username,elasticsearch_password,monitoring_username,monitoring_password}`

## 服务定义结构

```text
metainfo.xml / configuration/{metricbeat-env,metricbeat-site}.xml
themes/theme.json / widgets.json / metrics.json
package/scripts/{params.py,metricbeat.py,service_check.py}
```
