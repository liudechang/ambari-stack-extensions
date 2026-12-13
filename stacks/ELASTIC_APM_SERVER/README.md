# Elastic APM Server 9.2.3 — Ambari 服务定义

本目录是 Elastic APM Server 的 Ambari stack service definition，**不包含二进制安装包**。

- Ambari 服务名：`ELASTIC_APM_SERVER`
- 版本：**9.2.3**（与 Elasticsearch/Kibana 一致）
- 组件：`APM_SERVER`（MASTER）：node2，8200（intake）
- 运行用户：`apm-server`
- 输出：Elasticsearch `http://ambari-node2.example.com:9200`
- Kibana：`http://ambari-node2.example.com:5601`（Observability → APM）
- 部署记录：[`ambari/build/ELASTIC_APM_SERVER-DEPLOY.md`](../../build/ELASTIC_APM_SERVER-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| APM Server（linux-x86_64） | 9.2.3 | 约 12 MB | <https://artifacts.elastic.co/downloads/apm-server/apm-server-9.2.3-linux-x86_64.tar.gz> | `/data/apm-server/apm-server-9.2.3-linux-x86_64.tar.gz` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/ELASTIC_APM_SERVER/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/ELASTIC_APM_SERVER/` |

下载与解压：

```bash
mkdir -p /data/apm-server && cd /data/apm-server
curl -fL --retry 3 -O https://artifacts.elastic.co/downloads/apm-server/apm-server-9.2.3-linux-x86_64.tar.gz
tar xzf apm-server-9.2.3-linux-x86_64.tar.gz
```

> 华为云镜像未同步 apm-server 包，使用官方源（约 12 MB）。

## 部署摘要

1. 解压到 `/data/apm-server/apm-server-9.2.3-linux-x86_64`；脚本创建 `apm-server`
   用户、日志/PID 目录。
2. 生成 `apm-server.yml`：

```yaml
apm-server:
  host: "0.0.0.0:8200"
output.elasticsearch:
  hosts: ["http://ambari-node2.example.com:9200"]
kibana:
  host: "http://ambari-node2.example.com:5601"
```

3. 通过 Ambari REST 注册 → INSTALL → STARTED。
4. 访问：`http://ambari-node2.example.com:8200/`（快速链接：APM Server API）。

## 验证

```bash
curl -s http://192.0.2.12:8200/ | head -c 200
# {"version":"9.2.3","publish_ready":true,...}

# 发送一个测试 transaction
curl -X POST http://192.0.2.12:8200/intake/v2/events \
  -H 'Content-Type: application/x-ndjson' --data-binary \
  '{"metadata":{"service":{"name":"poc-test","agent":{"name":"manual","version":"1.0"}}}}
   {"transaction":{"id":"0123456789abcdef","trace_id":"0123456789abcdef0123456789abcdef","name":"GET /poc","type":"request","duration":1234,"result":"200","timestamp":1700000000000000,"span_count":{"started":0}}}'

curl -s 'http://192.0.2.12:9200/_cat/indices/traces-apm*?format=json'
# .ds-traces-apm-default-YYYY.MM.DD-000001
```

Kibana：**Observability → APM**（`http://192.0.2.12:5601/app/apm`）查看服务、
Transactions、Traces。

Ambari UI：

- 摘要“服务指标”：APM Server 节点、主机 CPU、主机内存、主机磁盘
- 指标页：4 个 GRAPH（CPU/内存/磁盘/网络）
- 热力图页：5 个 HEATMAP
- widget/layout：`ELASTIC_APM_SERVER_SUMMARY`（653）、`ELASTIC_APM_SERVER_HEATMAPS`（654）

## Security（ES 启用后）

- 输出 ES：`apm_system` / `CHANGE_ME`
- 连接 Kibana：`kibana_system` / `CHANGE_ME`
- 配置项：`apm-server-site/{elasticsearch_username,elasticsearch_password,kibana_username,kibana_password}`

## 服务定义结构

```text
metainfo.xml / configuration/{apm-server-env,apm-server-site}.xml
quicklinks/quicklinks.json / themes/theme.json
widgets.json / metrics.json
package/scripts/{params.py,apm_server.py,service_check.py}
```
