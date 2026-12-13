# Apache RocketMQ 5.5.1 — Ambari 服务定义

本目录是 RocketMQ 的 Ambari stack service definition（metainfo、配置、theme、widgets、
quicklinks、Python 3 脚本），**不包含二进制安装包**。安装包需按下面的地址下载后放置到虚拟机。

- Ambari 服务名：`ROCKETMQ`
- 版本：**5.5.1**
- 组件：
  - `ROCKETMQ_NAMESRV`（NameServer）：node3，9876
  - `ROCKETMQ_BROKER`（Broker）：node3，10911（brokerIP1=192.0.2.13）
- 附属 Web UI：RocketMQ Dashboard 2.0.0，node3:8081（随 NameServer 启停）
- 详细部署记录：[`ambari/build/ROCKETMQ-DEPLOY.md`](../../build/ROCKETMQ-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| RocketMQ 二进制 | 5.5.1 | 约 121 MB | <https://repo.huaweicloud.com/apache/rocketmq/5.5.1/rocketmq-all-5.5.1-bin-release.zip> | `/data/rocketmq/rocketmq-all-5.5.1-bin-release.zip` |
| RocketMQ Dashboard（可执行 jar） | 2.0.0 | 约 91 MB | <https://repo1.maven.org/maven2/org/apache/rocketmq/rocketmq-dashboard/2.0.0/rocketmq-dashboard-2.0.0.jar> | `/data/rocketmq/dashboard/rocketmq-dashboard-2.0.0.jar` |
| JDK | 8 | — | OS 仓库：`dnf install -y java-1.8.0-openjdk` | `/usr/lib/jvm/java-1.8.0-openjdk` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/ROCKETMQ/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/ROCKETMQ/` |

POC 实际文件的 SHA-256：

```text
2e919bb91b75105ab8962e26872fb273d5c64247d5071847a3131a6c7ff00aa6  rocketmq-all-5.5.1-bin-release.zip
09ca2cc44aff4615a2628703846e7795afd028c23c31ca384f1ea139aa76ce29  rocketmq-dashboard-2.0.0.jar
```

下载与校验：

```bash
mkdir -p /data/rocketmq/dashboard
curl -fL --retry 3 -o /data/rocketmq/rocketmq-all-5.5.1-bin-release.zip \
  https://repo.huaweicloud.com/apache/rocketmq/5.5.1/rocketmq-all-5.5.1-bin-release.zip
curl -fL --retry 3 -o /data/rocketmq/dashboard/rocketmq-dashboard-2.0.0.jar \
  https://repo1.maven.org/maven2/org/apache/rocketmq/rocketmq-dashboard/2.0.0/rocketmq-dashboard-2.0.0.jar

sha256sum -c <<'EOF'
2e919bb91b75105ab8962e26872fb273d5c64247d5071847a3131a6c7ff00aa6  /data/rocketmq/rocketmq-all-5.5.1-bin-release.zip
09ca2cc44aff4615a2628703846e7795afd028c23c31ca384f1ea139aa76ce29  /data/rocketmq/dashboard/rocketmq-dashboard-2.0.0.jar
EOF
```

> Dashboard 在 GitHub 的最新 release 为 3.0.0 但没有可直接使用的发布包；
> 实际使用 Maven Central 的 2.0.0 可执行 jar。

## 部署摘要

1. 解压到 `/data/rocketmq/rocketmq-all-5.5.1-bin-release`；Dashboard jar 放入
   `/data/rocketmq/dashboard/`。
2. 内存配置：NameServer 512 MB、Broker 1024 MB、Dashboard 512 MB（脚本会把
   `runserver.sh` 的 4G / `runbroker.sh` 的 8G 改为配置值，幂等）。
3. `brokerIP1` 必须使用 192.0.2.x（VirtualBox NAT 的 198.51.100.15 无法跨节点访问）；
   `namesrv_addr=ambari-node3.example.com:9876`。
4. 通过 Ambari REST 注册：创建服务 → 创建 `ROCKETMQ_NAMESRV`/`ROCKETMQ_BROKER` →
   分配 node3 → 提交 `rocketmq-env`/`namesrv`/`broker` 配置 → INSTALL → STARTED。
5. 验证：

```bash
export JAVA_HOME=/usr/lib/jvm/java-1.8.0-openjdk
cd /data/rocketmq/rocketmq-all-5.5.1-bin-release
sh bin/mqadmin clusterList -n 127.0.0.1:9876
sh bin/mqadmin sendMessage -n 127.0.0.1:9876 -t TestTopic -p 'hello'
```

Dashboard：`http://ambari-node3.example.com:8081/`（Ambari 摘要右侧“快速链接”已接入；
启动 NameServer 时自动启动，配置项 `dashboard_enabled/dashboard_port`）。

完整步骤、快速链接格式（Ambari 3.0 要求 `configuration.links[].port`）与验证见
[`ROCKETMQ-DEPLOY.md`](../../build/ROCKETMQ-DEPLOY.md)。

## 服务定义结构

```text
metainfo.xml                      # 服务/组件、quicklinks、themes
configuration/
  rocketmq-env.xml                # 安装目录、用户、JDK、堆、日志、Dashboard 配置
  namesrv.xml                     # NameServer 端口
  broker.xml                      # 集群名、broker 名/ID、端口、namesrv、brokerIP1、存储
quicklinks/quicklinks.json        # 摘要“快速链接” -> RocketMQ Dashboard
themes/theme.json                 # SETTINGS 布局 + widgets
widgets.json                      # ROCKETMQ_SUMMARY（6 图）+ ROCKETMQ_HEATMAPS（5 图）
metrics.json                      # AMS 主机指标元数据
role_command_order.json           # Broker 依赖 NameServer
package/scripts/
  params.py / rocketmq_namesrv.py / rocketmq_broker.py / service_check.py
```
