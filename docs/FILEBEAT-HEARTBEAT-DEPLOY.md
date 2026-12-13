# Filebeat + Heartbeat 9.2.3 部署记录

日期：2026-11-18
环境：Ambari 3.0.0 + BIGTOP 3.3.0 三节点 POC（node1/node2/node3）

## 结论

Elastic Observability 的日志与可用性采集已补齐：

| 服务 | 组件 | 主机 | 用途 | Ambari |
| --- | --- | --- | --- | --- |
| `FILEBEAT` | `FILEBEAT`（SLAVE/ALL） | node1/2/3 | 采集系统日志 → Logstash 5044 → ES `logstash-*` | STARTED 3/3 |
| `HEARTBEAT` | `HEARTBEAT`（SLAVE/1） | node1 | HTTP 可用性监控（ES/Kibana/Logstash/APM/Ambari） | STARTED 1/1 |

## 产物

| 产物 | 版本 | 大小 | 地址 |
| --- | --- | --- | --- |
| Filebeat | 9.2.3 | 约 69 MB | https://artifacts.elastic.co/downloads/beats/filebeat/filebeat-9.2.3-linux-x86_64.tar.gz |
| Heartbeat | 9.2.3 | 约 44 MB | https://artifacts.elastic.co/downloads/beats/heartbeat/heartbeat-9.2.3-linux-x86_64.tar.gz |

> 国内镜像未同步 beats 9.2.3。官方源使用 8 连接分 4 段 Range 并行下载后
> `cat` 合并，并用 `gzip -t` 校验（注意最后一段 end 必须覆盖到 size-1）。

## 关键配置

Filebeat（每节点）：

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
path.data: /data/filebeat/data
path.logs: /data/filebeat/logs
```

Heartbeat（node1）：

```yaml
heartbeat.monitors:
  - type: http
    id: elasticsearch
    urls: ["http://ambari-node2.example.com:9200/"]
    schedule: '@every 10s'
  - type: http
    id: kibana
    urls: ["http://ambari-node2.example.com:5601/api/status"]
  - type: http
    id: logstash
    urls: ["http://ambari-node3.example.com:9600/"]
  - type: http
    id: apm
    urls: ["http://ambari-node2.example.com:8200/"]
  - type: http
    id: ambari
    urls: ["http://ambari-node1.example.com:8080/"]
output.elasticsearch:
  hosts: ["http://ambari-node2.example.com:9200"]
setup.kibana:
  host: "http://ambari-node2.example.com:5601"
```

两个采集器均以 root 运行（Filebeat 读取系统日志、Heartbeat 可选 ICMP）。

## 部署过程

1. node1 分段并行下载两个 tar.gz 并校验；Filebeat 分发到 node2/node3，
   三节点解压；Heartbeat 仅 node1 解压。
2. 服务定义分发到 stack 目录并重启 Ambari Server。
3. REST 注册两个服务 → INSTALL → STARTED。
4. 摘要视图通过 `ambari/build/appjs-inject-filebeat-heartbeat.js` 注入；
   指标/热力图 layout 由 `test/filebeat-heartbeat-widgets/create_widgets.py` 创建。

## 验证

```bash
# Filebeat：Logstash 索引中应有系统日志
curl -s 'http://192.0.2.12:9200/logstash-*/_search?q=messages&size=1&pretty'

# Heartbeat：heartbeat-* 数据
curl -s 'http://192.0.2.12:9200/_cat/indices/heartbeat*?format=json'
curl -s 'http://192.0.2.12:9200/heartbeat-*/_search?size=1&pretty'
```

Kibana：

- **Observability → Uptime**：`http://192.0.2.12:5601/app/uptime`
- **Discover**：选择 `logstash-*` / `heartbeat-*` 查看日志与监控数据

## Ambari UI

- Filebeat：摘要节点 3/3、主机 CPU/内存/磁盘；指标页 4 图；热力图 5 图
- Heartbeat：摘要节点 1/1、主机 CPU/内存/磁盘；指标页 4 图；热力图 5 图

## 启停

- Ambari：服务 `FILEBEAT` / `HEARTBEAT` → Start/Stop
- 手动：
  ```bash
  # Filebeat（每节点）
  su -s /bin/bash root -c 'cd /data/filebeat/filebeat-9.2.3-linux-x86_64 && nohup ./filebeat -c filebeat.yml -e >> /data/filebeat/logs/filebeat.out 2>&1 &'
  # Heartbeat（node1）
  su -s /bin/bash root -c 'cd /data/heartbeat/heartbeat-9.2.3-linux-x86_64 && nohup ./heartbeat -c heartbeat.yml -e >> /data/heartbeat/logs/heartbeat.out 2>&1 &'
  ```

## 已知限制

- Filebeat 输出到 Logstash，索引为 `logstash-*`（传统索引，非 `logs-*` 数据流）；
  Observability Logs 应用对新数据流支持更好，传统索引可在 Discover 查看。
- Heartbeat 仅监控 HTTP 端点，未启用 ICMP/TCP；可在 `heartbeat-site` 扩展。
- 两个采集器均以 root 运行（POC 简化）。
