# Kibana 9.2.3 — Ambari 服务定义

本目录是 Kibana 的 Ambari stack service definition，**不包含二进制安装包**。

- Ambari 服务名：`KIBANA`
- 版本：**9.2.3**（与 Elasticsearch 一致）
- 组件：`KIBANA_SERVER`（MASTER）：node2，5601
- 运行用户：`kibana`
- 依赖：Elasticsearch（node2:9200）
- 部署记录：[`ambari/build/KIBANA-LOGSTASH-DEPLOY.md`](../../build/KIBANA-LOGSTASH-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Kibana（linux-x86_64，自带 Node.js） | 9.2.3 | 约 351 MB | <https://mirrors.huaweicloud.com/kibana/9.2.3/kibana-9.2.3-linux-x86_64.tar.gz> | `/data/kibana/kibana-9.2.3-linux-x86_64.tar.gz` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/KIBANA/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/KIBANA/` |

下载与解压：

```bash
mkdir -p /data/kibana && cd /data/kibana
curl -fL --retry 3 -O https://mirrors.huaweicloud.com/kibana/9.2.3/kibana-9.2.3-linux-x86_64.tar.gz
tar xzf kibana-9.2.3-linux-x86_64.tar.gz
```

## 部署摘要

1. 解压到 `/data/kibana/kibana-9.2.3`；脚本创建 `kibana` 用户、数据/日志/PID 目录。
2. 生成 `config/kibana.yml`（5601、ES 地址 `http://ambari-node2.example.com:9200`）与
   `config/node.options`（`--max-old-space-size=512`）。
3. 通过 Ambari REST 注册：创建服务 → `KIBANA_SERVER` → 分配 node2 →
   提交 `kibana-env`/`kibana-site` → INSTALL → STARTED。
4. 访问：`http://ambari-node2.example.com:5601/`（摘要快速链接：Kibana Web UI）。

## 登录与中文界面

- Elasticsearch 已启用 X-Pack Security，Kibana 连接 ES 使用 `kibana_system` /
  `CHANGE_ME`（`kibana-site/elasticsearch_username`、`elasticsearch_password`）。
- 浏览器登录 Kibana：`elastic` / `CHANGE_ME`（ES superuser）。
- 界面语言由 `kibana-site/i18n_locale` 控制，默认 **`zh-CN`**，写入 `kibana.yml` 的
  `i18n.locale`；改为 `en` 后重启 Kibana 即切回英文。Security、Stack Monitoring、
  Alerting 等应用的菜单与大部分文案已中文化，少数新功能/专有名词仍为英文。
- 已启用能力：Stack Monitoring（ES/Kibana/Logstash）、Security（登录与权限检查正常，
  Detection Rules/Cases 可用）、Alerting（3 条 POC 规则 + Server Log 连接器）。

### Alerting 规则

脚本 `test/kibana-alerting/create_rules.mjs` 幂等创建（已存在则跳过），动作写入 Kibana
Server Log（`/data/kibana/logs/kibana.out`）：

| 规则 | 数据源 | 条件 |
| --- | --- | --- |
| POC: Elasticsearch 集群状态 RED | `.monitoring-es-*` | `metricset.name=cluster_stats` 且 `elasticsearch.cluster.stats.status=red`，5 分钟内 > 0 条 |
| POC: 服务拨测失败 (Heartbeat down) | `heartbeat-*` | `monitor.status=down`，5 分钟内 > 0 条 |
| POC: Logstash JVM 堆使用率 > 90% | `.monitoring-logstash-*` | `max(logstash.node.stats.jvm.mem.heap_used_percent) > 90` |

Kibana 菜单：**告警和规则 / Alerting**（`/app/management/insightsAndAlerting/triggersActionsAlerts`），
规则页 `/app/alerting`。弹窗"Create these out-of-the box rules"是 Stack Monitoring 自带规则，
可选择 Yes 额外创建。

Ambari UI：

- 摘要“服务指标”：Kibana Server 节点、主机 CPU、主机内存、主机磁盘
- 指标页：4 个 GRAPH（CPU/内存/磁盘/网络）
- 热力图页：5 个 HEATMAP
- widget/layout：`KIBANA_SUMMARY`（501）、`KIBANA_HEATMAPS`（502）

## 服务定义结构

```text
metainfo.xml / configuration/{kibana-env,kibana-site}.xml
quicklinks/quicklinks.json / themes/theme.json
widgets.json / metrics.json
package/scripts/{params.py,kibana_server.py,service_check.py}
```
