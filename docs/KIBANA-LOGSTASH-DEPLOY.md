# Kibana 9.2.3 + Logstash 9.2.3 部署记录

日期：2026-11-18
环境：Ambari 3.0.0 + BIGTOP 3.3.0 三节点 POC（node1/node2/node3）

## 结论

Elastic Stack 的另外两个组件已部署并以 Ambari 服务注册成功：

| 服务 | 组件 | 主机 | 端口 | Ambari 状态 |
| --- | --- | --- | --- | --- |
| `KIBANA` | `KIBANA_SERVER` | node2 | 5601（Web UI） | **STARTED 1/1** |
| `LOGSTASH` | `LOGSTASH_SERVER` | node3 | 9600（API）、5044（Beats）、5000（TCP JSON） | **STARTED 1/1** |

- Kibana：`http://192.0.2.12:5601/`（302 → `/spaces/enter`，`/app/home` 200）
- Logstash：`http://192.0.2.13:9600/`（`status: green`）
- 端到端：TCP 5000 发送 JSON → Logstash → Elasticsearch `logstash-2026.11.18`（1 条文档）
- 两个服务均提供：摘要“服务指标”、指标页（4 图）、热力图页（5 图）、快速链接

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Kibana | 9.2.3 | 约 351 MB | https://mirrors.huaweicloud.com/kibana/9.2.3/kibana-9.2.3-linux-x86_64.tar.gz | `/data/kibana/kibana-9.2.3-linux-x86_64.tar.gz` |
| Logstash | 9.2.3 | 约 418 MB | https://mirrors.huaweicloud.com/logstash/9.2.3/logstash-9.2.3-linux-x86_64.tar.gz | `/data/logstash/logstash-9.2.3-linux-x86_64.tar.gz` |

两者均解压到对应目录（`kibana-9.2.3` / `logstash-9.2.3`），自带 JDK（Kibana 自带 Node.js）。
版本与 Elasticsearch 9.2.3 保持一致。

## 关键配置

Kibana（`kibana-site`）：

```yaml
server.port: 5601
server.host: "0.0.0.0"
server.name: "poc-kibana"
elasticsearch.hosts: ["http://ambari-node2.example.com:9200"]
path.data: /data/kibana/data
```

- 运行用户 `kibana`，Node 堆上限 512 MB（`config/node.options`）
- 日志：`/data/kibana/logs/kibana.out`

Logstash（`logstash-site`）：

```yaml
api.http.host: "0.0.0.0"
api.http.port: 9600
path.data: /data/logstash/data
path.logs: /data/logstash/logs
pipeline.workers: 2
```

- 运行用户 `logstash`，JVM 512 MB（`config/jvm.options`）
- Pipeline：`config/poc-pipeline.conf`
  - 输入：`beats` 5044、`tcp` 5000（json_lines）
  - 输出：`elasticsearch` → `http://ambari-node2.example.com:9200`，索引 `logstash-%{+YYYY.MM.dd}`
  - `stdout { codec => rubydebug }`

## 部署过程与问题修复

1. **Kibana 启动较慢（约 75 秒）**：`/api/status` 在启动初期返回 503
   `{"status":{"overall":{"level":"unavailable"}}}`，随后变为 `degraded`（taskManager
   插件降级），UI 正常可用。POC 可接受；生产环境应配置
   `xpack.encryptedSavedObjects.encryptionKey` 等密钥。
2. **Logstash 停止卡住**：初次启动的 PID 文件可能指向包装 shell，Ambari STOP
   执行后 Java 进程仍在，请求长时间 IN_PROGRESS。
   - 脚本 stop 增加回退：`pgrep -f '[o]rg.logstash.Logstash' | xargs -r kill`，
     并等待 9600 端口关闭，必要时 `kill -9`。
   - start 完成后用 `pgrep` 重写 PID 文件，确保 stop 可靠。
3. **Logstash 索引名转义 bug**：pipeline 中写成 `logstash-%%{+YYYY.MM.dd}`，
   实际生成索引 `logstash-%2026.11.18`。修正为单 `%` 后索引为
   `logstash-2026.11.18`。
4. **指标页签/热力图需要 Ambari 重启**：widget/layout 通过 REST 创建后，
   需重启 Ambari Server 才能加载到服务模型；Kibana 的 `widgets.json`/`metrics.json`
   必须随服务定义一起分发（首次分发早于文件生成，导致指标页签缺失）。
5. **页面渲染延迟**：指标页/热力图首次进入约需 40–60 秒加载 AMS 数据，
   验证脚本等待时间已调整为 50 秒。

## Ambari UI

- 摘要“服务指标”：Kibana / Logstash Server 节点数、主机 CPU、主机内存、主机磁盘
- 指标页：4 个 GRAPH（CPU、内存、磁盘、网络）
- 热力图页：5 个 HEATMAP（CPU User/System、内存、磁盘、网络）
- 快速链接：`Kibana Web UI` → `http://ambari-node2.example.com:5601/`；
  `Logstash API` → `http://ambari-node3.example.com:9600/`
- widget/layout：501/502（Kibana）、503/504（Logstash）

## 验证

```bash
# Kibana
curl -sI http://192.0.2.12:5601/ | head -3          # 302 /spaces/enter
curl -s  http://192.0.2.12:5601/api/status | head -c 200

# Logstash
curl -s http://192.0.2.13:9600/ | head -c 300        # status green

# 端到端（TCP 5000 → ES）
printf '{"message":"hello logstash v2"}\n' > /dev/tcp/192.0.2.13/5000
curl -s 'http://192.0.2.12:9200/logstash-2026.11.18/_search?q=hello&pretty'
```

UI 截图：`test/screenshots/kibana-{summary-kpi,metrics,heatmaps}.png`、
`logstash-{summary-kpi,metrics,heatmaps}.png`。

## 启停

- Ambari：服务 `KIBANA` / `LOGSTASH` → Start/Stop
- 手动：
  ```bash
  # Kibana
  su -s /bin/bash kibana -c 'cd /data/kibana/kibana-9.2.3 && nohup bin/kibana >> /data/kibana/logs/kibana.out 2>&1 &'
  # Logstash
  su -s /bin/bash logstash -c 'cd /data/logstash/logstash-9.2.3 && nohup bin/logstash -f config/poc-pipeline.conf --path.settings config >> /data/logstash/logs/logstash.out 2>&1 &'
  ```

## 已知限制

- 单节点 Kibana/Logstash；Logstash pipeline 为示例（Beats/TCP → ES）。
- Kibana 状态 `degraded`（taskManager 插件），不影响 Discover/仪表盘基本功能。
- 未启用 Elastic Security（ES/Kibana 均为 POC 无认证模式）。
