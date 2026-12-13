# Elastic APM Server 9.2.3 部署记录（Observability）

日期：2026-11-18
环境：Ambari 3.0.0 + BIGTOP 3.3.0 三节点 POC（node1/node2/node3）

## 结论

Elastic Observability 的核心数据入口 **APM Server 9.2.3** 已部署并注册为 Ambari 服务：

- 服务：`ELASTIC_APM_SERVER`，组件 `APM_SERVER`（node2）
- 端口：**8200**（APM intake），Ambari 状态 **STARTED 1/1**
- 输出：Elasticsearch `http://ambari-node2.example.com:9200`
- Kibana Observability → APM 页面可用（`/app/apm` HTTP 200）
- 数据链路验证：intake 发送 transaction → ES 数据流
  `.ds-traces-apm-default-2026.11.18-000001`（1 条文档）

## 产物

| 产物 | 版本 | 大小 | 地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| APM Server | 9.2.3 | 约 12 MB | https://artifacts.elastic.co/downloads/apm-server/apm-server-9.2.3-linux-x86_64.tar.gz | `/data/apm-server/apm-server-9.2.3-linux-x86_64.tar.gz` |

> 华为云镜像未同步 apm-server；官方源（约 75 KB/s，12 MB 约 3 分钟）。

解压目录：`/data/apm-server/apm-server-9.2.3-linux-x86_64`（tar 内顶层目录名带
`-linux-x86_64`，服务定义中的 `apm_server_home` 已按此设置）。

## 关键配置（apm-server.yml）

```yaml
apm-server:
  host: "0.0.0.0:8200"
output.elasticsearch:
  hosts: ["http://ambari-node2.example.com:9200"]
kibana:
  host: "http://ambari-node2.example.com:5601"
```

- 运行用户 `apm-server`，日志 `/data/apm-server/logs/apm-server.out`
- Secret token 留空（POC 不启用 Agent 认证）

## 部署过程

1. 下载并解压（首次解压失败是因为下载未完成，残留目录已清理后重新解压）。
2. 服务定义分发到
   `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/ELASTIC_APM_SERVER/`，
   重启 Ambari Server。
3. REST 注册：创建服务 → `APM_SERVER` 组件 → 分配 node2 → 提交
   `apm-server-env`/`apm-server-site` → INSTALL → STARTED。
4. 发送测试 transaction（intake v2），ES 创建 `traces-apm-*` 数据流。
5. 创建指标/热力图 widget 与 layout（653/654），重启 Ambari 加载；
   摘要视图通过 `ambari/build/appjs-inject-apm.js` 注入 `app.js`。

## Ambari UI

- 摘要“服务指标”：`1/1` APM Server 节点、主机 CPU、主机内存、主机磁盘
- 指标页：4 个 GRAPH（CPU、内存、磁盘、网络）
- 热力图页：5 个 HEATMAP（CPU User/System、内存、磁盘、网络）
- 快速链接：`APM Server API` → `http://ambari-node2.example.com:8200/`

> 指标页/热力图首次进入约需 60–70 秒加载 AMS 数据（验证脚本等待 70 秒）。

## 与 Elastic Observability 的关系

Elastic Observability 由 Kibana 的 Observability 应用（Logs / Metrics / APM /
Uptime）与后端数据组成：

- **APM**：本服务（APM Server 8200）+ APM Agent（Java/Node/Python 等）
- **Logs**：可接入 Filebeat / Logstash（已部署 Logstash 9.2.3）
- **Metrics**：可接入 Metricbeat / Elastic Agent
- **Uptime/Synthetics**：需要 Elastic Agent / Heartbeat

Kibana 9.2.3 已内置 Observability 应用，访问
`http://192.0.2.12:5601/app/observability` 与 `/app/apm`。

## 验证

```bash
curl -s http://192.0.2.12:8200/      # version 9.2.3, publish_ready true
curl -s 'http://192.0.2.12:9200/_cat/indices/traces-apm*?format=json'
# .ds-traces-apm-default-2026.11.18-000001
```

## 启停

- Ambari：服务 `ELASTIC_APM_SERVER` → Start/Stop
- 手动：
  ```bash
  su -s /bin/bash apm-server -c 'cd /data/apm-server/apm-server-9.2.3-linux-x86_64 && nohup ./apm-server -c apm-server.yml >> /data/apm-server/logs/apm-server.out 2>&1 &'
  ```

## 已知限制

- 单节点 APM Server，未启用 secret token/TLS。
- 仅验证 intake → ES；完整 APM 体验需在业务应用中接入 APM Agent。
- Metrics/Logs/Uptime 数据需另行接入 Metricbeat/Filebeat/Elastic Agent。
