# Apache RocketMQ 5.5.1 部署记录

日期：2026-11-11
环境：Ambari 3.0.0 + BIGTOP 3.3.0 三节点 POC（node1/node2/node3）

## 结论

RocketMQ **5.5.1（当前最新稳定版）** 已通过 Ambari 部署并验证：

- NameServer 与 Broker 均运行在 node3（192.0.2.13）
- NameServer 端口 9876，Broker 端口 10911
- `mqadmin clusterList` 显示 broker 已注册
- 消息发送与消费端到端验证通过
- RocketMQ Dashboard 2.0.0 部署在 node3:8081，摘要页“快速链接”已接入
  （`RocketMQ Dashboard` → `http://ambari-node3.example.com:8081/`）

## 组件与端口

| 组件 | 主机 | 端口/关键配置 |
| --- | --- | --- |
| ROCKETMQ_NAMESRV | node3 | 9876（同时负责启停 Dashboard） |
| ROCKETMQ_BROKER | node3 | 10911，brokerIP1=192.0.2.13，namesrv=ambari-node3.example.com:9876 |
| RocketMQ Dashboard | node3 | 8081（非 Ambari 组件，随 NameServer 启停） |

## 安装路径与内存

- 二进制：`rocketmq-all-5.5.1-bin-release.zip`（120 MB，华为镜像）
- 解压路径：`/data/rocketmq/rocketmq-all-5.5.1-bin-release`
- JDK：`/usr/lib/jvm/java-1.8.0-openjdk`
- JVM 堆：NameServer 512 MB、Broker 1024 MB（脚本启动时自动把
  `runserver.sh` 的 4G、`runbroker.sh` 的 8G 改成配置值，幂等）
- 消息存储：`/data/rocketmq/store`；日志：`/data/rocketmq/logs`

## Ambari 服务定义

`ambari/stacks/ROCKETMQ/`（已纳入 git）：

```
metainfo.xml
configuration/rocketmq-env.xml   # 安装目录、用户、JDK、堆、日志
configuration/namesrv.xml        # NameServer 端口
configuration/broker.xml         # 集群名、broker 名/ID、端口、namesrv、brokerIP1、存储、角色、刷盘
themes/theme.json                # SETTINGS 布局 + widgets（关键）
widgets.json                     # ROCKETMQ_SUMMARY 6 图 + ROCKETMQ_HEATMAPS 5 图
metrics.json                     # AMS 主机指标元数据
quicklinks/quicklinks.json       # 摘要“快速链接”-> RocketMQ Dashboard
role_command_order.json          # Broker 依赖 NameServer
package/scripts/
  params.py                      # 配置读取、namesrv 地址与 brokerIP1 自动解析
  rocketmq_namesrv.py
  rocketmq_broker.py
  service_check.py
```

`broker.namesrv_addr` 留空时会根据 `clusterHostInfo.rocketmq_namesrv_hosts`
自动拼接 `host:9876`；本次部署在配置版本 v4 中显式设置为
`ambari-node3.example.com:9876`。

## 部署过程与修正

1. 服务定义分发到
   `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/ROCKETMQ/`，
   重启 Ambari Server；artifacts 为 `metrics_descriptor`、`widgets_descriptor`。
2. REST 流程：创建服务 → 创建 `ROCKETMQ_NAMESRV`/`ROCKETMQ_BROKER` 组件 →
   分配 node3 → 提交 `desired_config`（3 个类型）→ INSTALL → STARTED。
3. 首次 INSTALL 失败：配置里的 `rocketmq_home` 写成
   `/data/rocketmq/rocketmq-5.5.1-bin-release`，与实际解压目录
   `rocketmq-all-5.5.1-bin-release` 不一致。
   - 修正服务定义与 `params.py` 默认值，提交 `rocketmq-env` v2。
4. 启动后 `mqadmin clusterList` 显示 broker 注册地址为 NAT 网卡
   `198.51.100.15:10911`（VirtualBox 环境），跨节点客户端无法访问。
   - 增加 `broker.broker_ip1` 配置（默认留空时自动取主机名 IPv4），
     `broker.conf` 写入 `brokerIP1=192.0.2.13`，提交 `broker` v3 并重启服务。
5. 配置页对空 `namesrv_addr` 显示必填告警，提交 `broker` v4 显式设置
   `ambari-node3.example.com:9876`。

## 前端 UI（与 Doris 一致）

- 因服务创建前 `widgets.json` 已存在，Ambari 自动导入
  `ROCKETMQ_SUMMARY` / `ROCKETMQ_HEATMAPS` 布局，指标页与热力图页开箱可用。
- 通过注入已部署的 `app.js`（无 Node 构建环境）补充：
  - `hasHeatmapSection` 服务列表加入 `ROCKETMQ`（热力图页签）
  - `serviceCustomViewsMap` 加入 `App.MainDashboardServiceRocketmqView`
  - `loadServiceSummary` 中同步定义视图（修复直接刷新时只显示组件）
  - 摘要服务指标视图（`rocketmq.js` + `rocketmq.hbs`）：
    Broker 存储使用率、NameServer 节点数、Broker 节点数、Broker 主机 CPU
  - 指标加载等待 clusterName 与组件模型就绪（最多 20 秒）
- 源码改动已同步到 `ambari-web`：
  `views/main/service/services/rocketmq.js`、
  `templates/main/service/services/rocketmq.hbs`、
  `views.js`、`info/summary.js`、`models/stack_service.js`。

## 验证

```bash
export JAVA_HOME=/usr/lib/jvm/java-1.8.0-openjdk
cd /data/rocketmq/rocketmq-all-5.5.1-bin-release

sh bin/mqadmin clusterList -n 127.0.0.1:9876
# DefaultCluster  broker-a  0  192.0.2.13:10911  V5_5_1 ...

sh bin/mqadmin sendMessage -n 127.0.0.1:9876 -t TestTopic -p 'hello-rocketmq-5.5.1'
# SEND_OK

sh bin/mqadmin consumeMessage -n 127.0.0.1:9876 -t TestTopic -b broker-a -i 0 -c 5
# BODY: hello-rocketmq-5.5.1
```

UI（无头浏览器截图在 `test/screenshots/`）：

- 摘要：组件 + 服务指标（Broker 存储 30.3% / 40.1 GB / 132.2 GB、
  NameServer 节点 1/1、Broker 节点 1/1、Broker 主机 CPU）
- 配置：SETTINGS 下 RocketMQ NameServer / RocketMQ Broker / General 三个分区
- 指标：6 个图表（NameServer/Broker CPU、内存，Broker 磁盘、网络）
- 热力图：NameServer/Broker CPU、内存、磁盘、网络
- 快速链接：`RocketMQ Dashboard` → `http://ambari-node3.example.com:8081/`
  （无头浏览器验证，截图 `test/screenshots/quicklinks-rocketmq.png`）

## RocketMQ Dashboard 与快速链接

Dashboard 版本：**2.0.0**（Maven Central
`org/apache/rocketmq/rocketmq-dashboard/2.0.0`，91 MB jar；GitHub 最新
3.0.0 无可用发布包）。

- 安装路径：`/data/rocketmq/dashboard/rocketmq-dashboard-2.0.0.jar`
- 启动方式：NameServer 脚本 start 时自动启动（`dashboard_enabled=true`），
  端口 `dashboard_port`（默认 8081），JVM `dashboard_heap_size`（默认 512 MB）；
  stop 时一并停止
- 连接地址：`ambari-node3.example.com:9876`，VIP 通道关闭
- 日志：`/data/rocketmq/logs/dashboard.out`
- 手动启动：
  ```bash
  cd /data/rocketmq/dashboard
  export JAVA_HOME=/usr/lib/jvm/java-1.8.0-openjdk
  nohup $JAVA_HOME/bin/java -Xms256m -Xmx512m -jar rocketmq-dashboard-2.0.0.jar \
    --server.port=8081 --rocketmq.config.namesrvAddr=ambari-node3.example.com:9876 \
    --rocketmq.config.isVIPChannel=false > /data/rocketmq/logs/dashboard.out 2>&1 &
  ```

Ambari 3.0 的 quicklinks 格式要求与 2.x 不同：端口属性必须放在
`configuration.links[].port` 对象中，否则
`/api/v1/stacks/.../services/<SVC>/quicklinks` 返回 500，摘要页不显示链接。
正确结构参考：

```json
{
  "name": "default",
  "description": "Default quick links for ROCKETMQ",
  "configuration": {
    "links": [{
      "name": "rocketmq_dashboard",
      "label": "RocketMQ Dashboard",
      "component_name": "ROCKETMQ_NAMESRV",
      "url": "%@://%@:%@/",
      "requires_user_name": "false",
      "port": {
        "http_property": "dashboard_port",
        "http_default_port": "8081",
        "https_property": "dashboard_port",
        "https_default_port": "8081",
        "regex": "",
        "site": "rocketmq-env"
      }
    }]
  }
}
```

`dashboard_port` 通过 `desired_config`（rocketmq-env v3，配置版本 5）提交，
快速链接主机取 `ROCKETMQ_NAMESRV` 所在节点 node3。

## 注意

- 单机 NameServer + 单 Broker（ASYNC_MASTER、异步刷盘），仅适合 POC。
- node3 内存 5.5 GB，RocketMQ 约占 1.5 GB（NameServer 512M + Broker 1G）。
- 如恢复 Hyper-V，不影响 RocketMQ（不依赖 AVX2）。
- Broker 注册地址必须使用 192.0.2.x 网段（brokerIP1），否则跨节点客户端无法连接。
