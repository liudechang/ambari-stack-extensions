# Metricbeat 9.2.3 部署记录（Observability Hosts/Metrics 数据）

日期：2026-11-18
环境：Ambari 3.0.0 + BIGTOP 3.3.0 三节点 POC（node1/node2/node3）

## 结论

Metricbeat **9.2.3** 已部署到三节点并注册为 Ambari 服务：

- 服务：`METRICBEAT`，组件 `METRICBEAT`（SLAVE，ALL），node1/node2/node3
- 采集：system 模块（CPU/内存/网络/磁盘/文件系统/load/process/uptime），10s
- 输出：Elasticsearch `http://ambari-node2.example.com:9200`
- 数据流：`metricbeat-*`（Elasticsearch 中可查）
- 用途：Kibana **Observability → Infrastructure / Hosts** 显示三台主机指标

## 产物

| 产物 | 版本 | 大小 | 地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Metricbeat | 9.2.3 | 约 75 MB | https://artifacts.elastic.co/downloads/beats/metricbeat/metricbeat-9.2.3-linux-x86_64.tar.gz | `/data/metricbeat/metricbeat-9.2.3-linux-x86_64.tar.gz` |

> 华为云、清华、中科大、CERNET 等镜像未同步 beats 9.2.3（tar.gz 与 RPM 均 404）。
> 官方源单连接约 25–75 KB/s，本次使用 4 段 Range 并行下载后 `cat` 合并，
> 总耗时约 20 分钟。

## 关键配置（metricbeat.yml）

```yaml
metricbeat.modules:
  - module: system
    metricsets:
      - cpu
      - memory
      - network
      - disk
      - filesystem
      - load
      - process
      - process_summary
      - uptime
    period: 10s
    processes: ['.*']
    cpu.metrics: ["percentages", "normalized_percentages"]

output.elasticsearch:
  hosts: ["http://ambari-node2.example.com:9200"]

setup.kibana:
  host: "http://ambari-node2.example.com:5601"

path.data: /data/metricbeat/data
path.logs: /data/metricbeat/logs
```

- 运行用户 `metricbeat`，日志 `/data/metricbeat/logs/metricbeat.out`
- 三节点同一配置；Metricbeat 为 Go 程序，单节点内存占用约 50–100 MB

## 部署过程

1. node1 下载 tar.gz（分段并行），校验 tar 后 `scp` 到 node2/node3，
   三节点解压到 `/data/metricbeat/metricbeat-9.2.3-linux-x86_64`。
2. 服务定义分发到
   `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/METRICBEAT/`，
   重启 Ambari Server。
3. REST 注册：创建服务 → `METRICBEAT` 组件 → 分配 node1/node2/node3 →
   提交 `metricbeat-env`/`metricbeat-site` → INSTALL → STARTED。
4. 摘要视图通过 `ambari/build/appjs-inject-metricbeat.js` 注入 `app.js`；
   指标/热力图 layout 由 `test/metricbeat-widgets/create_widgets.py` 创建。
5. 验证：

```bash
curl -s 'http://192.0.2.12:9200/_cat/indices/metricbeat*?format=json'
curl -s 'http://192.0.2.12:9200/metricbeat*/_search?size=1&pretty'
```

Kibana：`http://192.0.2.12:5601/app/observability/overview` 的 **Hosts** 区域
已验证显示 node1/node2/node3（CPU、Load、RX、TX），截图
`test/screenshots/kibana-observability-hosts.png`。左侧 Infrastructure inventory
也可进入主机列表（`/app/infra` 在 9.2.3 中已改为新路由）。

## Ambari UI

- 摘要“服务指标”：Metricbeat 节点数（3/3）、主机 CPU、主机内存、主机磁盘
- 指标页：4 个 GRAPH（CPU、内存、磁盘、网络）
- 热力图页：5 个 HEATMAP
- widget/layout：`METRICBEAT_SUMMARY`、`METRICBEAT_HEATMAPS`

## 启停

- Ambari：服务 `METRICBEAT` → Start/Stop（三节点组件）
- 手动（每节点）：
  ```bash
  su -s /bin/bash metricbeat -c 'cd /data/metricbeat/metricbeat-9.2.3-linux-x86_64 && nohup ./metricbeat -c metricbeat.yml -e >> /data/metricbeat/logs/metricbeat.out 2>&1 &'
  ```

## 已知限制

- 仅采集 system 模块；如需日志采集需另装 Filebeat（或使用已部署的 Logstash）。
- 未安装 Kibana 的 Metricbeat 仪表盘（可在 Metricbeat 上执行 `setup --dashboards`）。
- 三节点各自独立采集，无集中配置管理（Elastic Agent/Fleet 可替代）。
