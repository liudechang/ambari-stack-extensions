# Heartbeat 9.2.3 — Ambari 服务定义

本目录是 Heartbeat 的 Ambari stack service definition，**不包含二进制安装包**。

- Ambari 服务名：`HEARTBEAT`
- 版本：**9.2.3**
- 组件：`HEARTBEAT`（SLAVE，1）：node1
- 运行用户：`root`
- 监控项（HTTP，每 10s）：Elasticsearch 9200、Kibana 5601、Logstash 9600、
  APM Server 8200、Ambari 8080
- 输出：Elasticsearch `http://ambari-node2.example.com:9200`（`heartbeat-*`）
- 用途：Kibana **Observability → Uptime** 查看各服务可用性
- 部署记录：[`ambari/build/FILEBEAT-HEARTBEAT-DEPLOY.md`](../../build/FILEBEAT-HEARTBEAT-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Heartbeat（linux-x86_64） | 9.2.3 | 约 44 MB | <https://artifacts.elastic.co/downloads/beats/heartbeat/heartbeat-9.2.3-linux-x86_64.tar.gz> | `/data/heartbeat/heartbeat-9.2.3-linux-x86_64.tar.gz` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/HEARTBEAT/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/HEARTBEAT/` |

下载与解压：

```bash
mkdir -p /data/heartbeat && cd /data/heartbeat
curl -fL --retry 3 -O https://artifacts.elastic.co/downloads/beats/heartbeat/heartbeat-9.2.3-linux-x86_64.tar.gz
tar xzf heartbeat-9.2.3-linux-x86_64.tar.gz
```

## 部署摘要

1. 解压到 `/data/heartbeat/heartbeat-9.2.3-linux-x86_64`。
2. 脚本生成 `heartbeat.yml`（每个服务一个 HTTP monitor，`@every 10s`）：

```yaml
heartbeat.monitors:
  - type: http
    id: elasticsearch
    urls: ["http://ambari-node2.example.com:9200/"]
    schedule: '@every 10s'
  - type: http
    id: kibana
    urls: ["http://ambari-node2.example.com:5601/api/status"]
    ...
output.elasticsearch:
  hosts: ["http://ambari-node2.example.com:9200"]
setup.kibana:
  host: "http://ambari-node2.example.com:5601"
```

3. 通过 Ambari REST 注册 → INSTALL → STARTED。
4. 验证：

```bash
curl -s 'http://192.0.2.12:9200/heartbeat-*/_search?size=1&pretty'
```

Kibana：`http://192.0.2.12:5601/app/uptime` 查看各 monitor 的 UP/DOWN 状态。

Ambari UI：摘要服务指标（Heartbeat 节点、主机 CPU/内存/磁盘）、指标页 4 图、
热力图页 5 图。

## Security（ES 启用后）

- 输出：`beats_writer` / `CHANGE_ME`
- ES HTTP 拨测：`es_reader` / `CHANGE_ME`（`monitor_elasticsearch_username/password`）
- Kibana `/api/status` 为公开端点，无需认证

## 服务定义结构

```text
metainfo.xml / configuration/{heartbeat-env,heartbeat-site}.xml
themes/theme.json / widgets.json / metrics.json
package/scripts/{params.py,heartbeat.py,service_check.py}
```
