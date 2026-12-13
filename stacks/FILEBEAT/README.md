# Filebeat 9.2.3 — Ambari 服务定义

本目录是 Filebeat 的 Ambari stack service definition，**不包含二进制安装包**。

- Ambari 服务名：`FILEBEAT`
- 版本：**9.2.3**
- 组件：`FILEBEAT`（SLAVE，ALL）：node1 / node2 / node3
- 运行用户：`root`（读取 /var/log 系统日志）
- 采集：`/var/log/ambari-agent/ambari-agent.log`、`/var/log/ambari-server/ambari-server.out`、`/var/log/hadoop-hdfs/*.log、/var/log/hadoop-yarn/*.log、/var/log/hbase/*.log`（filestream）
- 输出：Logstash Beats 输入 `ambari-node3.example.com:5044` → Elasticsearch
- 部署记录：[`ambari/build/FILEBEAT-HEARTBEAT-DEPLOY.md`](../../build/FILEBEAT-HEARTBEAT-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Filebeat（linux-x86_64） | 9.2.3 | 约 69 MB | <https://artifacts.elastic.co/downloads/beats/filebeat/filebeat-9.2.3-linux-x86_64.tar.gz> | `/data/filebeat/filebeat-9.2.3-linux-x86_64.tar.gz` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/FILEBEAT/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/FILEBEAT/` |

> 国内镜像未同步 beats 9.2.3，使用官方源（可分段并行下载）。

下载与解压（每个节点）：

```bash
mkdir -p /data/filebeat && cd /data/filebeat
curl -fL --retry 3 -O https://artifacts.elastic.co/downloads/beats/filebeat/filebeat-9.2.3-linux-x86_64.tar.gz
tar xzf filebeat-9.2.3-linux-x86_64.tar.gz
```

## 部署摘要

1. 三节点解压到 `/data/filebeat/filebeat-9.2.3-linux-x86_64`。
2. 脚本生成 `filebeat.yml`：

```yaml
filebeat.inputs:
  - type: filestream
    id: system-logs
    enabled: true
    paths:
      - /var/log/ambari-agent/ambari-agent.log
      - /var/log/ambari-server/ambari-server.out
      - /var/log/hadoop-hdfs/*.log
      - /var/log/hadoop-yarn/*.log
      - /var/log/hbase/*.log
output.logstash:
  hosts: ["ambari-node3.example.com:5044"]
```

3. 通过 Ambari REST 注册 → INSTALL → STARTED。
4. 验证：

```bash
curl -s 'http://192.0.2.12:9200/logstash-*/_search?q=filebeat&size=1&pretty'
```

Kibana：**Discover** 选择 `logstash-*` / `filebeat-*` 数据视图查看日志。

Ambari UI：摘要服务指标（Filebeat 节点数、主机 CPU/内存/磁盘）、指标页 4 图、
热力图页 5 图。

## Security（ES 启用后）

Filebeat 输出到 Logstash `node3:5044`（beats input），该端口未启用认证；ES 认证由
Logstash 输出插件使用 `logstash_internal` 完成，Filebeat 侧无需改动。

## 服务定义结构

```text
metainfo.xml / configuration/{filebeat-env,filebeat-site}.xml
themes/theme.json / widgets.json / metrics.json
package/scripts/{params.py,filebeat.py,service_check.py}
```
