# Elasticsearch 9.2.3 — Ambari 服务定义

本目录是 Elasticsearch 的 Ambari stack service definition（metainfo、配置、theme、
quicklinks、Python 3 脚本），**不包含二进制安装包**。安装包需按下面的地址下载后放置到虚拟机。

- Ambari 服务名：`ELASTICSEARCH`
- 版本：**9.2.3**（国内镜像可用的最新版本；9.5.6 仅官方源提供，见下文）
- 组件：`ELASTICSEARCH_SERVER`（Elasticsearch Node）：node2，9200（HTTP）/ 9300（Transport）
- 运行用户：`elasticsearch`（Elasticsearch 禁止以 root 运行）
- 部署记录：[`ambari/build/ELASTICSEARCH-DEPLOY.md`](../../build/ELASTICSEARCH-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Elasticsearch 二进制（linux-x86_64，自带 JDK） | 9.2.3 | 约 687 MB | <https://mirrors.huaweicloud.com/elasticsearch/9.2.3/elasticsearch-9.2.3-linux-x86_64.tar.gz> | `/data/elasticsearch/elasticsearch-9.2.3-linux-x86_64.tar.gz` |
| SHA-512 校验文件 | 9.2.3 | — | <https://mirrors.huaweicloud.com/elasticsearch/9.2.3/elasticsearch-9.2.3-linux-x86_64.tar.gz.sha512> | 同目录 `.sha512` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/ELASTICSEARCH/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/ELASTICSEARCH/` |

下载与校验：

```bash
mkdir -p /data/elasticsearch
cd /data/elasticsearch
curl -fL --retry 3 -O https://mirrors.huaweicloud.com/elasticsearch/9.2.3/elasticsearch-9.2.3-linux-x86_64.tar.gz
curl -fsL -O https://mirrors.huaweicloud.com/elasticsearch/9.2.3/elasticsearch-9.2.3-linux-x86_64.tar.gz.sha512
sha512sum -c elasticsearch-9.2.3-linux-x86_64.tar.gz.sha512
tar xzf elasticsearch-9.2.3-linux-x86_64.tar.gz
```

### 关于最新版本 9.5.6

Elasticsearch 当前最新稳定版为 **9.5.6**（2026-11），但：

- 仅 Elastic 官方源 `https://artifacts.elastic.co/downloads/elasticsearch/elasticsearch-9.5.6-linux-x86_64.tar.gz` 提供；
- 国内镜像（华为云 `mirrors.huaweicloud.com/elasticsearch/`、清华、中科大、南大等）
  的 `elasticsearch` 二进制目录目前只同步到 **9.2.3**，9.5.6 的 tar.gz / RPM 均不可得；
- 官方源在国内实测约 30 KB/s，800 MB 需数小时。

因此本 POC 使用国内镜像可用的 **9.2.3**。如需升级 9.5.6，可在能访问官方源的机器下载
tar.gz 后复制到 `/data/elasticsearch/`，解压并按相同目录布局替换，修改
`elasticsearch-env/elasticsearch_home` 后重启服务即可（服务定义与配置兼容 9.x）。

## 部署摘要

1. 在 node2 解压到 `/data/elasticsearch/elasticsearch-9.2.3`（包内自带 JDK，无需系统 JDK）。
2. 服务脚本自动：
   - 创建系统用户 `elasticsearch`；
   - 创建 `/data/elasticsearch/{data,logs,run}` 并授权；
   - 生成 `config/elasticsearch.yml`（`single-node`、`0.0.0.0:9200`、关闭 X-Pack Security/ML）；
   - 写入 `config/jvm.options.d/heap.options`（默认 `-Xms1024m -Xmx1024m`）。
3. 通过 Ambari REST 注册：创建服务 → 创建 `ELASTICSEARCH_SERVER` → 分配 node2 →
   提交 `elasticsearch-env`/`elasticsearch-site` → INSTALL → STARTED。
4. 验证：

```bash
curl -s http://127.0.0.1:9200/ | python3 -m json.tool
curl -s 'http://127.0.0.1:9200/_cluster/health?pretty'
# 建索引与检索
curl -X PUT http://127.0.0.1:9200/poc-index
curl -X POST http://127.0.0.1:9200/poc-index/_doc -H 'Content-Type: application/json' \
  -d '{"message":"hello elasticsearch"}'
curl -s 'http://127.0.0.1:9200/poc-index/_search?q=hello&pretty'
```

Ambari 摘要右侧“快速链接”已接入 **Elasticsearch API**（`http://ambari-node2.example.com:9200/`）。

## 关键配置

| 配置 | 默认值 | 说明 |
| --- | --- | --- |
| `elasticsearch-env/elasticsearch_home` | `/data/elasticsearch/elasticsearch-9.2.3` | 安装根目录 |
| `elasticsearch-env/elasticsearch_user` | `elasticsearch` | 运行用户（非 root） |
| `elasticsearch-env/heap_size` | `1024` MB | JVM 堆 |
| `elasticsearch-env/data_dir` | `/data/elasticsearch/data` | 索引数据 |
| `elasticsearch-env/log_dir` | `/data/elasticsearch/logs` | 日志 |
| `elasticsearch-site/cluster_name` | `poc-es` | 集群名 |
| `elasticsearch-site/http_port` | `9200` | HTTP REST |
| `elasticsearch-site/transport_port` | `9300` | 节点间传输 |
| `elasticsearch-site/discovery_type` | `single-node` | 单节点发现 |
| `elasticsearch-site/xpack_security_enabled` | `true` | 启用账号密码（HTTP 明文，仅内网 POC） |
| `elasticsearch-site/xpack_security_http_ssl_enabled` | `false` | POC 不启用 HTTP TLS |
| `elasticsearch-site/xpack_ml_enabled` | `false` | POC 关闭 ML |

## Security（已启用）

从 2026-11-18 起集群启用了 X-Pack Security（Basic 许可证，HTTP 非 TLS，仅适用于内网 POC）。
首次启用步骤：把 `xpack_security_enabled` 改为 `true` → 重启 ES → 执行
`bin/elasticsearch-setup-passwords auto -b` 生成内置用户密码 → 通过 REST 改为下表固定密码。

| 用户 | 密码 | 角色 / 用途 |
| --- | --- | --- |
| `elastic` | `CHANGE_ME` | superuser；管理员、es-hadoop 测试、Kibana 登录 |
| `kibana_system` | `CHANGE_ME` | Kibana 服务连接 ES |
| `logstash_internal` | `CHANGE_ME` | `logstash_writer`：写 `logstash-*`、`poc-*` |
| `beats_writer` | `CHANGE_ME` | `beats_writer`：写 `metricbeat-*`、`heartbeat-*`、`.monitoring-*` |
| `stack_monitor` | `CHANGE_ME` | `stack_monitor`：Stack Monitoring 采集 ES/Kibana/Logstash 指标（cluster monitor + 索引 read/monitor） |
| `apm_system` | `CHANGE_ME` | APM Server 写入 `traces-apm*` 等 |
| `es_reader` | `CHANGE_ME` | `es_reader`：只读，用于 Ambari 摘要页浏览器直连 ES REST |

REST 验证：

```bash
curl -u elastic:'CHANGE_ME' http://127.0.0.1:9200/_cluster/health?pretty
curl -u es_reader:'CHANGE_ME' http://127.0.0.1:9200/_cat/indices
```

Kibana 登录使用 `elastic` 账号。Ambari 摘要页从浏览器直连 ES，因此 ES 视图的
`fetch` 已带 `Authorization: Basic es_reader:...` 请求头（`appjs-inject-es-kylin.js` 与已部署
`app.js` 同步修改）。

## 快照与恢复（Snapshot）

本 POC 使用**本地文件系统仓库**（ES 官方 `repository-hdfs` 插件包 53.9 MB，官方源实测
数 KB/s，未能在部署窗口内下载完成；如网络允许可按下文 HDFS 方式补装）。

- 仓库路径：`/data/elasticsearch/snapshots`（`elasticsearch-env/snapshot_repo_path`，
  脚本写入 `path.repo`），运行用户 `elasticsearch` 可写。
- 仓库：`poc-fs`（type `fs`，`compress=true`）。
- 已创建快照：`snap-2026-11-19`（66 个分片，`SUCCESS`，约 64 秒，约 1.1 GB）。
- 定时策略：`poc-daily`（每天 00:30 执行，保留 7 天、至少 3 个、最多 10 个）。

```bash
# 注册仓库
curl -u elastic:'CHANGE_ME' -X PUT http://127.0.0.1:9200/_snapshot/poc-fs \
  -H 'Content-Type: application/json' \
  -d '{"type":"fs","settings":{"location":"/data/elasticsearch/snapshots","compress":true}}'
# 创建快照
curl -u elastic:'CHANGE_ME' -X PUT \
  'http://127.0.0.1:9200/_snapshot/poc-fs/snap-2026-11-19?wait_for_completion=true' \
  -H 'Content-Type: application/json' \
  -d '{"indices":"*","ignore_unavailable":true,"include_global_state":true}'
# 查看
curl -u elastic:'CHANGE_ME' 'http://127.0.0.1:9200/_snapshot/poc-fs/_all?pretty'
```

### 可选：快照到 HDFS

HDFS 目录已准备：`/user/elasticsearch/snapshots`（owner `elasticsearch`，`hdfs://ambari-node1.example.com:8020`）。
需要先在 ES 节点安装并重启：

```bash
# 停止 ES 后安装
/data/elasticsearch/elasticsearch-9.2.3/bin/elasticsearch-plugin install --batch \
  https://artifacts.elastic.co/downloads/elasticsearch-plugins/repository-hdfs/repository-hdfs-9.2.3.zip
# 重启 ES 后注册 HDFS 仓库
curl -u elastic:'CHANGE_ME' -X PUT http://127.0.0.1:9200/_snapshot/poc-hdfs \
  -H 'Content-Type: application/json' \
  -d '{"type":"hdfs","settings":{"uri":"hdfs://ambari-node1.example.com:8020",
       "path":"/user/elasticsearch/snapshots","load_defaults":"true"}}'
```

## 中文支持

- Elasticsearch 本身与语言无关；中文检索需分词器。本集群已安装官方插件 **analysis-smartcn 9.2.3**
  （下载 <https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-smartcn/analysis-smartcn-9.2.3.zip>，
  安装：`bin/elasticsearch-plugin install --batch file:///data/elasticsearch/analysis-smartcn-9.2.3.zip`）。
- 示例：

```bash
curl -u elastic:'CHANGE_ME' -X PUT http://127.0.0.1:9200/poc-zh-demo \
  -H 'Content-Type: application/json' \
  -d '{"settings":{"analysis":{"analyzer":{"zh_smartcn":{"type":"smartcn"}}}},
       "mappings":{"properties":{"title":{"type":"text","analyzer":"zh_smartcn"}}}}'
curl -u elastic:'CHANGE_ME' http://127.0.0.1:9200/poc-zh-demo/_analyze \
  -H 'Content-Type: application/json' \
  -d '{"analyzer":"smartcn","text":"国家互联网信息办公室发布新规"}'
# -> 中华人民共和国 | 国家 | 互联网 | 信息 | 办公室 | 发布 | 新 | 规
```

- 也可用内置 `cjk`（二元切分，无需插件）或第三方 IK（需匹配 9.2.3 版本，生态常滞后）。
- 中文文本请确保客户端以 UTF-8 发送（Windows Git Bash 直接 `-d '中文'` 可能按 GBK 编码导致
  `Invalid UTF-8`，建议把 JSON 写入 UTF-8 文件后 `--data-binary @file`）。

## Ambari UI

- **摘要“服务指标”**（7 项）：集群状态（ES `/_cluster/health`）、
  Elasticsearch 节点、索引数量、文档总数、JVM 堆使用（ES `/_nodes/stats/jvm`）、
  主机磁盘、主机 CPU（AMS 主机指标）
- **指标页**：`ELASTICSEARCH_SUMMARY` 布局，4 个 GRAPH（CPU/内存/磁盘/网络）
- **热力图页**：`ELASTICSEARCH_HEATMAPS` 布局，5 个 HEATMAP
- 摘要页从浏览器直连 `http://node2:9200`，因此 ES 需启用 CORS
  （`http.cors.enabled=true`、`http.cors.allow-origin=*`，默认已开启）
- 服务已存在时 widgets.json 不会自动导入，使用
  `test/elasticsearch-widgets/create_es_widgets.py` 创建 widget/layout；
  摘要视图通过 `ambari/build/appjs-inject-es-kylin.js` 注入部署的 `app.js`

## 服务定义结构

```text
metainfo.xml                      # 服务/组件、quicklinks、themes
configuration/
  elasticsearch-env.xml           # 安装目录、用户、堆、数据/日志/PID 目录
  elasticsearch-site.xml          # 集群名、端口、监听地址、发现方式、X-Pack 开关
quicklinks/quicklinks.json        # 摘要“快速链接” -> Elasticsearch API
themes/theme.json                 # SETTINGS 布局 + widgets
role_command_order.json           # service check 依赖节点启动
package/scripts/
  params.py / elasticsearch_server.py / service_check.py
```
