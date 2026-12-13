# Apache Doris 4.1.5 部署记录

日期：2026-11-11
环境：Ambari 3.0.0 + BIGTOP 3.3.0 三节点 POC（node1/node2/node3）

## 结论

Doris **4.1.5（当前最新版本）** 已部署并验证通过：

- FE 运行在 node2（192.0.2.12）
- BE 运行在 node3（192.0.2.13）
- 端到端测试：建库 → 建表 → 插入 → 查询均成功

## 架构与端口

| 组件 | 主机 | 端口 |
|------|------|------|
| DORIS_FE | node2 | 8030（Web UI）、9030（MySQL 协议）、9010（edit log）、9020（RPC） |
| DORIS_BE | node3 | 9060（be_port）、18040（Web）、9050（心跳）、8060（BRPC） |

## 部署方式

1. **二进制包**：`apache-doris-4.1.5-bin-x64.tar.gz`（4.1 GB），来自
   `https://apache-doris-releases.oss-cn-beijing.aliyuncs.com/`
   - node1 解压到 `/data/doris/apache-doris-4.1.5-bin-x64`
   - `fe` 目录分发到 node2，`be` 目录分发到 node3

2. **Ambari 服务定义**：`ambari/stacks/DORIS/`（已纳入 git）
   - 注册到 `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/DORIS/`
   - 组件：`DORIS_FE`（MASTER）、`DORIS_BE`（SLAVE）
   - 脚本已适配 Python 3、JDK 17、预解压路径、低内存配置

3. **配置**：`doris-env` / `fe` / `be` 三类（XML + 集群配置）
   - `fe_heap_size=2048`（MB）
   - `be_mem_limit=2G`
   - 数据目录：`/data/doris/fe-meta`、`/data/doris/be-storage`
   - 日志：`/data/doris/log/fe`、`/data/doris/log/be`

## 关键环境要求与已做的修复

1. **AVX2**：Doris BE 二进制要求 AVX2。
   - 初始 VirtualBox 因 Hyper-V 占用 VT-x 而使用 NEM/WHPX 后端，未暴露 AVX2，BE 启动报 `Illegal instruction`。
   - 解决：管理员执行 `bcdedit /set hypervisorlaunchtype off` 并重启宿主机，VirtualBox 改用 VT-x，AVX2 可用。
   - 恢复 WSL2/Docker：`bcdedit /set hypervisorlaunchtype auto` + 重启。

2. **swap**：BE 拒绝在开启 swap 时启动。
   - `swapoff -a`，并注释 `/etc/fstab` 中的 swap 行（已持久化）。

3. **vm.max_map_count**：需 > 2000000。
   - `/etc/sysctl.d/99-doris.conf` 写入 `vm.max_map_count=2000000`。

4. **文件描述符**：
   - `/etc/security/limits.d/99-doris.conf`：`nofile 655350`、`nproc 655350`。
   - 启动 BE 前执行 `ulimit -n 655350`。

5. **JDK 17**：FE 要求 JDK 17（`/usr/lib/jvm/java-17-openjdk`），fe.conf 中指定 `JAVA_HOME`。

6. **端口冲突**：node3 的 8040 已被 Hadoop NodeManager 占用，BE `webserver_port` 改为 **18040**。

7. **Ambari 配置关联**：通过 REST API 直接添加服务时，Ambari 不会自动创建服务的配置映射；
   脚本已改为“配置优先、内置默认值兜底”，不依赖映射也能运行。

8. **重启后的遗留 STOP 请求**：宿主机重启后，重启前未完成的 STOP 请求会被 Agent 重连后执行，
   导致服务回到 INSTALLED。`start-cluster.sh` 已修复：检测到服务 desired_state 冲突时，
   先置 INSTALLED 再置 STARTED，强制触发启动。

## 验证

```bash
# BE 心跳
mysql -h127.0.0.1 -P9030 -uroot -e 'SHOW BACKENDS\G'
#   Alive: true, BePort: 9060, LastHeartbeat: 2026-11-11 19:41:38

# 端到端
mysql -h127.0.0.1 -P9030 -uroot -e "
  CREATE DATABASE IF NOT EXISTS poc_db;
  USE poc_db;
  CREATE TABLE t1 (id INT, name VARCHAR(50))
    DISTRIBUTED BY HASH(id) BUCKETS 1
    PROPERTIES('replication_num'='1');
  INSERT INTO t1 VALUES (1,'hello'),(2,'doris');
  SELECT * FROM t1 ORDER BY id;"
# 结果：
# id  name
# 1   hello
# 2   doris
```

访问：
- Doris Web UI：`http://192.0.2.12:8030/`
- MySQL 协议：`192.0.2.12:9030`（root，无密码）

## 日常启停

- 启动：`bash bin/start-cluster.sh`（已包含 DORIS 服务）
- 仅配置/启动 BE：`bash bin/doris-be-setup.sh`
- 停止：`bash bin/stop-cluster.sh`

## Ambari 界面完善与 Ambari Metrics 集成（2026-11-11 晚）

### 组件命名

采用“显示名加注”方案（内部 ID 不变）：

- `DORIS_FE` 显示名：`Doris Frontend (FE)`
- `DORIS_BE` 显示名：`Doris Backend (BE)`
- 配置页 SETTINGS 分区标题：`Doris Frontend` / `Doris Backend`

`FE`/`BE` 为 Doris 官方组件名（Frontend/Backend），类似 HDFS 的 NameNode/DataNode。

### SETTINGS 页签生效（根因与修复）

1. **配置版本未被选中**：`clusterconfig.selected=0`，服务没有生效配置版本，
   前端 `service_config_versions` API 返回空。
   - 修复：`update ambari.clusterconfig set selected=1 where config_id in (...)`。
   - 通过 REST 添加的服务不会自动生成配置版本，需一次 `PUT /clusters/poc`
     提交 `desired_config` 建立 `serviceconfig` + `serviceconfigmapping`。
2. **theme.json 缺少 widgets**：`setConfigsToContainer` 只把有 `widgetType`
   的属性放入 subsection，导致 SECTION 为空、所有属性落回 ADVANCED。
   - 修复：theme.json 增加 `configuration.widgets`（19 个属性，`text-field`/`directory`）。
   - 注意：修改 stack 定义后需 `systemctl restart ambari-server` 并刷新浏览器。

### 4 个页签与摘要服务指标

- 指标页：`ambari/stacks/DORIS/widgets.json` 中 `DORIS_SUMMARY` 布局，6 个 GRAPH widget
  （FE/BE 的 CPU、内存、磁盘、网络），基于 AMS 主机指标。
- 热力图页：`widgets.json` 中 `DORIS_HEATMAPS` 布局（5 个 HEATMAP widget），
  前端 `hasHeatmapSection` 加入 `DORIS`。
- 摘要服务指标：仿照 HDFS/YARN 的摘要 KPI 数值面板（不是折线图），
  新增 `App.MainDashboardServiceDorisView`
  （`ambari-web/app/views/main/service/services/doris.js` + 模板
  `templates/main/service/services/doris.hbs`），并注册到
  `views/main/service/info/summary.js` 的 `serviceCustomViewsMap`。
  显示 7 个服务级 KPI：
  - Backend 存储：使用率（%）与 已用/总量（GB）
  - 查询 QPS：`doris_fe_query_total` 两次采样差分（5 秒）
  - FE 连接数：`doris_fe_connection_total`（并显示 `connection_max`）
  - 内部表数量：`doris_fe_internal_table_num`（并显示 `internal_database_num`）
  - Frontend 节点：已启动数 / 总数
  - Backend 节点：已启动数 / 总数
  - Backend 主机 CPU：User + System（%）
  数据来源：
  - 节点数：Ambari 组件模型（`App.MasterComponent`/`App.SlaveComponent`）
  - 存储与 CPU：Ambari 主机指标 API（`hosts/{host}?fields=metrics/disk,metrics/cpu`，数据源为 AMS）
  - QPS/连接数/表数量：Doris FE REST `/metrics`（Prometheus 文本，端口 8030）。
    Doris FE 已返回 `Access-Control-Allow-Origin: *`，前端可直接跨域取值；
    主机 IP 通过 Ambari `hosts/{host}?fields=Hosts/ip` 获取。
- 服务先于 widgets.json 创建时，Ambari 不会生成默认 widget layout，
  可用 REST 手工创建 widget 与 layout（示例见下）。

### Ambari Metrics 2.7.6 部署

- 构建：Ambari 2.7.6 源码，跳过 grafana 与 legacy storm-sink（`-Prpm`）；
  HBase 2.0.2 / Phoenix 5.0.0 / Hadoop 3.1.1 预先从华为镜像下载到 target 目录。
- RPM：`ambari-metrics-collector`（node1）、`ambari-metrics-monitor`（三节点）、
  `ambari-metrics-hadoop-sink`（三节点），`rpm -ivh --nodeps` 安装
  （RPM 依赖 `python`，环境为 python2.7）。
  安装后创建 `ln -s /usr/lib/python2.6/site-packages/resource_monitoring
  /usr/lib/python3.9/site-packages/resource_monitoring`（AMS 3.0.0 服务定义路径）。
- 服务：`AMBARI_METRICS`，`METRICS_COLLECTOR@node1`、`METRICS_MONITOR@node1/2/3`。
- 关键配置：
  - `timeline.metrics.service.operation.mode = embedded`
  - `ams-hbase-site`：`hbase.cluster.distributed=false`、
    `hbase.zookeeper.quorum=ambari-node1.example.com`、
    `hbase.zookeeper.property.clientPort=61181`（避免与集群 ZK 2181 冲突）
  - `ams-env`/`ams-hbase-env`：把 content 模板中的 `{{java_home}}` 替换为
    `/usr/lib/jvm/java-1.8.0-openjdk`（AMS 2.7.6 需要 JDK 8，CMS GC）。
- 内存占用：collector 512 MB、embedded HBase Master 512 MB + RegionServer 768 MB。
- **HBase 指标 sink 依赖**：安装 `ambari-metrics-hadoop-sink` 后，HBase 的
  `hadoop-metrics2-hbase.properties` 会启用 `HadoopTimelineMetricsSink`，
  而该 sink 依赖 `commons-lang 2.x`（HBase lib 只有 commons-lang3）。
  - 必须把 `commons-lang-2.6.jar` 放到**所有** HBase 节点的
    `/usr/bigtop/3.3.0/usr/lib/hbase/lib/`（node1/2/3）；
    只在 node1 放会导致 node2/node3 的 RegionServer 启动失败
    （`ClassNotFoundException: org.apache.commons.lang.StringUtils`）。
  - 分发方式：node1 上放入本地 yum 仓库目录并通过 HTTP 下载，例如：
    `cp /usr/lib/ambari-metrics-collector/commons-lang-2.6.jar /var/www/html/bigtop/3.3.0/`，
    各节点 `curl -o /usr/bigtop/3.3.0/usr/lib/hbase/lib/commons-lang-2.6.jar http://ambari-node1.example.com/bigtop/3.3.0/commons-lang-2.6.jar`。
  - 修复后 `hbase shell status` 应显示 `1 active master ... 3 servers`。

### 手工创建 Doris widget layout（REST）

服务已存在但 widgets.json 后加时，需手工创建：

1. `POST /api/v1/clusters/poc/widgets`：创建 widget（`widget_type=GRAPH/HEATMAP`，
   `metrics` 数组含 `name/metric_path/service_name/component_name`，
   `values` 使用 `${metricName}` 表达式，可带换算如 `${mem_total}/1048576`）。
2. `POST /api/v1/clusters/poc/widget_layouts`：`section_name=DORIS_SUMMARY`
   （或 `DORIS_HEATMAPS`），`widgets` 为 `[{"id": <widgetId>}]` 数组。
3. Ambari 会为 admin 用户自动生成 active layout（`admin_doris_dashboard`）。

### 前端部署说明

当前部署未重新构建 ambari-web（VM 无 Node 构建环境），直接修改了已部署文件：

- `/usr/lib/ambari-server/web/javascripts/app.js`
  - `hasHeatmapSection` 服务列表加入 `DORIS`
  - `serviceCustomViewsMap` 加入 `DORIS` 并注入 `App.MainDashboardServiceDorisView`
    （等价源码见 `ambari-web/app/views/main/service/services/doris.js` 与模板）
  - `loadServiceSummary` 中在进入 DORIS 摘要前同步调用 `window.__defineDorisView()`
    （修复直接刷新时视图尚未定义、只显示组件的问题）
  - 视图的指标加载会等待 `clusterName` 与 DORIS 组件模型就绪（最多 20 秒重试），
    避免刷新后指标为空或节点显示 0/0
  - 修改前备份：`app.js.bak-*`
- 正式源码改动已同步到 `ambari/source/apache-ambari-3.0.0-src/ambari-web/`，
  重新构建前端后可直接替代注入方案。

## 注意

- BE 单副本（`replication_num=1`），仅适合 POC。
- node2/node3 内存有限（各 5.5 GB），FE 2 GB + BE 2 GB 为当前配置。
- node1 内存 7.5 GB，AMS 启动后可用约 1.7 GB。
- 若恢复 Hyper-V（WSL2/Docker），Doris BE 将无法启动，需再次禁用。
