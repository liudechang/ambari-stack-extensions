# Elasticsearch 9.2.3 部署记录

日期：2026-11-18
环境：Ambari 3.0.0 + BIGTOP 3.3.0 三节点 POC（node1/node2/node3）

## 结论

Elasticsearch **9.2.3** 已部署并以 Ambari 服务 `ELASTICSEARCH` 注册成功：

- 服务定义：`ambari/stacks/ELASTICSEARCH/`（metainfo、elasticsearch-env/site、
  theme、quicklinks、Python 3 脚本、README）
- 组件：`ELASTICSEARCH_SERVER`（Elasticsearch Node，node2），Ambari 状态 **1/1 STARTED**
- HTTP：`http://192.0.2.12:9200/`，Transport：9300
- 集群健康 `green`（单节点示例索引副本数设为 0）；建索引、写入、检索验证通过
- 摘要页“快速链接”已接入 **Elasticsearch API**

## 版本选择（为什么不是 9.5.6）

当前 Elasticsearch 最新稳定版为 **9.5.6**（2026-11），但：

- 仅官方源 `https://artifacts.elastic.co/downloads/elasticsearch/elasticsearch-9.5.6-linux-x86_64.tar.gz` 提供；
- 国内镜像（华为云 `mirrors.huaweicloud.com/elasticsearch/`、清华、中科大、南大、
  CERNET 等）的二进制目录目前只同步到 **9.2.3**，9.5.6 的 tar.gz / RPM 均不可得；
- 官方源国内实测约 30 KB/s（800 MB 需数小时）。

因此本次部署国内镜像可用的 **9.2.3**（2025-12 发布）。9.x 服务定义与配置兼容，
后续如需升级 9.5.6：在可访问官方源的机器下载 tar.gz，复制到
`/data/elasticsearch/` 解压，修改 `elasticsearch-env/elasticsearch_home`
并重启服务即可。

## 产物

| 产物 | 版本 | 大小 | 地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Elasticsearch tar.gz | 9.2.3 | 687 MB | https://mirrors.huaweicloud.com/elasticsearch/9.2.3/elasticsearch-9.2.3-linux-x86_64.tar.gz | `/data/elasticsearch/elasticsearch-9.2.3-linux-x86_64.tar.gz` |
| SHA-512 | — | — | 同目录 `.sha512` | 校验通过 |

SHA-512（实际文件）：

```
aa0121173c4391906c0abc69c5825d78598b894f465cec679304c24780f1877bb207bdf894bfd6f50b17773a05523c96a705a2901db847b6a1ef7de614231ae8  elasticsearch-9.2.3-linux-x86_64.tar.gz
```

## 关键配置

```yaml
cluster.name: poc-es
node.name: ambari-node2.example.com
path.data: /data/elasticsearch/data
path.logs: /data/elasticsearch/logs
network.host: 0.0.0.0
http.port: 9200
transport.port: 9300
discovery.type: single-node
xpack.security.enabled: false
xpack.ml.enabled: false
bootstrap.memory_lock: false
```

- 安装路径：`/data/elasticsearch/elasticsearch-9.2.3`
- 运行用户：`elasticsearch`（系统用户，ES 禁止 root）
- JVM 堆：1024 MB（`config/jvm.options.d/heap.options`）
- 包内自带 JDK（启动日志提示忽略系统 JAVA_HOME，使用 bundled JDK）
- 内存占用约 1.2 GB（node2 5.5 GB，与 DataNode/NodeManager/RegionServer 共存）

## 部署过程与问题修复

1. **镜像路径陷阱**：华为 `mirrors.huaweicloud.com/elasticstack/9.x/9.5.6/...`
   对不存在文件返回镜像门户 HTML（HTTP 200 + 13 KB），并非 tar.gz。
   - 用 `curl -r 0-1` 检查 gzip magic（`1f8b`）识别真实文件；
   - 真实的 Elastic 二进制目录是 `mirrors.huaweicloud.com/elasticsearch/<version>/`。
2. **安装包权限**：tar 包内文件权限为 `660 root:root`，`elasticsearch` 用户无法读取
   `config/jvm.options`（`java.nio.file.AccessDeniedException`）。
   - 脚本 install 中 `chown -R elasticsearch:elasticsearch $ELASTICSEARCH_HOME`。
3. **keystore 写入权限**：ES 首次启动需要在 `config/` 创建 `elasticsearch.keystore.tmp`，
   `config` 目录必须对 `elasticsearch` 用户可写。
   - 脚本把 `config/` 及 `config/jvm.options.d/` 的属主设为 `elasticsearch`。
4. **服务检查**：`service_check.py` 请求 `http://127.0.0.1:9200/` 并解析版本/集群名。
5. **Ambari Server systemd 重启循环**（本次开机启动集群时遇到）：
   - 现象：`systemctl status ambari-server` 显示 `activating (auto-restart)`，
     journal 反复报 `Ambari Server is already running`；API 实际可用。
   - 原因：开机自启的 Ambari Server 进程已存在，systemd 再次启动时 LSB 脚本检测到
     已有进程并 exit 1，systemd 判定失败后每 30 秒 auto-restart。
   - 修复：
     ```bash
     systemctl stop ambari-server || true
     pgrep -f '[o]rg.apache.ambari.server.controller.AmbariServer' | xargs -r kill
     # 等待进程退出（必要时 kill -9），然后
     rm -f /var/run/ambari-server/ambari-server.pid
     systemctl reset-failed ambari-server
     systemctl start ambari-server
     ```
   - 之后 `bin/start-cluster.sh` 成功启动全部基础服务
     （ZK 3/3、DataNode 3/3、NodeManager 3/3、HBase RS 3/3、TimelineReader 1/1）。

## Ambari UI：摘要 KPI / 指标页 / 热力图页

与服务定义一起提供：

- `widgets.json`：`ELASTICSEARCH_SUMMARY`（4 个 GRAPH：CPU、内存、磁盘、网络）
  与 `ELASTICSEARCH_HEATMAPS`（5 个 HEATMAP）
- `metrics.json`：`ELASTICSEARCH_SERVER` 的 AMS 主机指标元数据
- 服务已存在，widgets.json 不会自动导入，使用
  `test/elasticsearch-widgets/create_es_widgets.py` 通过 REST 创建
  widget（151-159）与 layout（401 `ELASTICSEARCH_SUMMARY`、402 `ELASTICSEARCH_HEATMAPS`）
- 摘要 KPI 视图：`ambari-web/app/views/main/service/services/elasticsearch.js`
  + `templates/.../elasticsearch.hbs`，注册到 `serviceCustomViewsMap`；
  `models/stack_service.js` 的 `hasHeatmapSection` 加入 `ELASTICSEARCH`
- 无 Node 构建环境，已通过 `ambari/build/appjs-inject-es-kylin.js` +
  `patch_appjs_es_kylin.py` 注入部署的 `app.js`（备份 `app.js.bak-es-kylin-*`）

摘要页“服务指标”7 项：

| KPI | 数据来源 |
| --- | --- |
| 集群状态（GREEN/YELLOW/RED） | ES REST `/_cluster/health` |
| Elasticsearch 节点（started/total） | Ambari 组件模型 |
| 索引数量 | ES REST `/_cat/indices` |
| 文档总数 | ES REST `/_cat/count` |
| JVM 堆使用 | ES REST `/_nodes/stats/jvm` |
| 主机磁盘 | AMS 主机指标 `metrics/disk` |
| 主机 CPU | AMS 主机指标 `metrics/cpu` |

摘要页从浏览器直接访问 `http://<node2-ip>:9200`，ES 需启用 CORS：
`elasticsearch-site` 新增 `http_cors_enabled=true`、`http_cors_allow_origin=*`，
脚本写入 `http.cors.*`（配置版本 v2）。

## 验证

```bash
curl -s http://192.0.2.12:9200/ | python3 -m json.tool
# version.number = 9.2.3, cluster_name = poc-es

curl -s 'http://192.0.2.12:9200/_cluster/health?pretty'
# status: green, number_of_nodes: 1

curl -X PUT http://192.0.2.12:9200/poc-index \
  -H 'Content-Type: application/json' \
  -d '{"settings":{"number_of_replicas":0}}'
curl -X POST http://192.0.2.12:9200/poc-index/_doc \
  -H 'Content-Type: application/json' \
  -d '{"message":"hello elasticsearch","from":"ambari-poc"}'
curl -X POST http://192.0.2.12:9200/poc-index/_refresh
curl -s 'http://192.0.2.12:9200/poc-index/_search?q=hello&pretty'
# hits.total.value = 1
```

Ambari：

- 服务状态 `ELASTICSEARCH = STARTED`，组件 `ELASTICSEARCH_SERVER 1/1`
- 配置版本 1（`elasticsearch-env` + `elasticsearch-site`）为 current
- 配置页 SETTINGS：Elasticsearch / General 两个分区
- 摘要“快速链接”：`Elasticsearch API -> http://ambari-node2.example.com:9200/`

## 启停

- Ambari：服务 `ELASTICSEARCH` → Start/Stop（`ELASTICSEARCH_SERVER`）
- 手动：
  ```bash
  su -s /bin/bash elasticsearch -c \
    '/data/elasticsearch/elasticsearch-9.2.3/bin/elasticsearch -d -p /data/elasticsearch/run/elasticsearch.pid'
  kill $(cat /data/elasticsearch/run/elasticsearch.pid)
  ```
- 日志：`/data/elasticsearch/logs/elasticsearch.log`

## 已知限制

- 单节点（`discovery.type=single-node`）；仅 POC。默认副本数的索引在单节点下
  健康为 `yellow`（副本无法分配），示例索引通过 `number_of_replicas: 0` 保持 `green`。
- 关闭 X-Pack Security（无 TLS/账号密码）与 ML；生产环境需开启。
- 当前版本 9.2.3；升级 9.5.6 需从官方源获取安装包（见“版本选择”）。
