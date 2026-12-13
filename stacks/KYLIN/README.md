# Apache Kylin 5.0.5 — Ambari 服务定义

本目录是 Kylin 的 Ambari stack service definition（metainfo、配置、theme、quicklinks、
Python 3 脚本），**不包含二进制安装包**。安装包需按下面的地址下载后放置到虚拟机。

- Ambari 服务名：`KYLIN`
- 版本：**5.0.5**（Apache Attic 项目，5.0.5 为最终版本）
- 组件：`KYLIN_SERVER`（MASTER）：node3，7070
- 依赖：ZooKeeper（服务发现）、HDFS（工作目录 `/kylin`）、PostgreSQL（元数据库）、
  JDK 8、Spark 3.3.0
- 详细部署记录：[`ambari/build/KYLIN-DEPLOY.md`](../../build/KYLIN-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Kylin 二进制 | 5.0.5 | 约 646 MB | <https://archive.apache.org/dist/kylin/apache-kylin-5.0.5/apache-kylin-5.0.5-bin.tar.gz> | `/data/kylin/apache-kylin-5.0.5-bin.tar.gz` |
| Spark（标准版，Kylin 定制版已失效） | 3.3.0 / Hadoop 3 | 约 286 MB | <https://repo.huaweicloud.com/apache/spark/spark-3.3.0/spark-3.3.0-bin-hadoop3.tgz> | `/data/kylin/spark-3.3.0-bin-hadoop3.tgz` |
| JDK | 8 | — | OS 仓库：`dnf install -y java-1.8.0-openjdk` | `/usr/lib/jvm/java-1.8.0-openjdk` |
| PostgreSQL（元数据库） | 13 | — | OS 仓库：`dnf install -y postgresql-server postgresql-contrib` | 本机 5432，库 `kylin`（用户 `kylin/kylin`） |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/KYLIN/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/KYLIN/` |

POC 实际文件的 SHA-256：

```text
84ffcdd17d183bc4255bc046d801f38c59658f2c61f337caee54d7aca206172b  apache-kylin-5.0.5-bin.tar.gz
306b550f42ce1b06772d6084c545ef8448414f2bf451e0b1175405488f2a322f  spark-3.3.0-bin-hadoop3.tgz
```

下载与校验：

```bash
mkdir -p /data/kylin
curl -fL --retry 3 -o /data/kylin/apache-kylin-5.0.5-bin.tar.gz \
  https://archive.apache.org/dist/kylin/apache-kylin-5.0.5/apache-kylin-5.0.5-bin.tar.gz
curl -fL --retry 3 -o /data/kylin/spark-3.3.0-bin-hadoop3.tgz \
  https://repo.huaweicloud.com/apache/spark/spark-3.3.0/spark-3.3.0-bin-hadoop3.tgz

sha256sum -c <<'EOF'
84ffcdd17d183bc4255bc046d801f38c59658f2c61f337caee54d7aca206172b  /data/kylin/apache-kylin-5.0.5-bin.tar.gz
306b550f42ce1b06772d6084c545ef8448414f2bf451e0b1175405488f2a322f  /data/kylin/spark-3.3.0-bin-hadoop3.tgz
EOF
```

其他安装过程需要、但无需单独下载的产物：

- **Hadoop 3.3.6 客户端 jar**：从集群 Bigtop HDFS 安装目录
  （`/usr/bigtop/3.3.0/usr/lib/hadoop*/`）复制到 `$KYLIN_HOME/lib/ext`。
- **Spark**：解压标准 Spark 3.3.0 到 `$KYLIN_HOME/spark`（Kylin 定制版下载链接已失效）。
- **HDFS 工作目录**：`sudo -u hdfs hdfs dfs -mkdir -p /kylin && chown root:root /kylin`。

## 部署摘要

1. 解压 Kylin 到 `/data/kylin/apache-kylin-5.0.5-bin`，标准 Spark 3.3.0 解压到
   `$KYLIN_HOME/spark`。
2. 创建 PostgreSQL 库与用户（`kylin/kylin`），首次启动自动建 `kylin_metadata_*` 表。
3. 关键配置 `conf/kylin.properties`：

```properties
server.port=7070
kylin.server.mode=all
kylin.env.zookeeper-connect-string=ambari-node1.example.com:2181,ambari-node2.example.com:2181,ambari-node3.example.com:2181
kylin.metadata.url=kylin_metadata@jdbc,driverClassName=org.postgresql.Driver,url=jdbc:postgresql://localhost:5432/kylin,username=kylin,password=CHANGE_ME
kylin.env.hdfs-working-dir=/kylin
```

4. 通过 Ambari REST 注册：创建服务 → 创建 `KYLIN_SERVER` → 分配 node3 →
   提交 `kylin-env`/`kylin-properties` → INSTALL → STARTED。
5. 访问：`http://ambari-node3.example.com:7070/kylin/index.html`（账号 `admin / KYLIN`）。
   Ambari 摘要右侧“快速链接”已接入 `Kylin Web UI`。

> 已知限制：标准 Spark 3.3.0 与 Kylin 定制版不兼容，Sparder/Spark 初始化报错；
> 集群未部署 Hive，SQL 查询/cube 构建功能暂不可用；`/kylin/` 根路径 500
>（`/kylin/index.html` 与 API 正常）。详见 DEPLOY.md。

完整步骤、8 项问题修复（JDK 17 → JDK 8、Hadoop jar、log4j/curator 冲突、
ReplayWorker 刷屏、HDFS 权限、metadata 初始化等）见
[`KYLIN-DEPLOY.md`](../../build/KYLIN-DEPLOY.md)。

## Ambari UI

- **摘要“服务指标”**（4 项）：Kylin Server 节点、主机 CPU、主机内存使用率、
  主机磁盘使用率（Ambari 组件模型 + AMS 主机指标）
- **指标页**：`KYLIN_SUMMARY` 布局，4 个 GRAPH（CPU/内存/磁盘/网络）
- **热力图页**：`KYLIN_HEATMAPS` 布局，5 个 HEATMAP
- 服务已存在时 widgets.json 不会自动导入，使用
  `test/kylin-widgets/create_kylin_widgets.py` 创建 widget/layout；
  摘要视图通过 `ambari/build/appjs-inject-es-kylin.js` 注入部署的 `app.js`

## 服务定义结构

```text
metainfo.xml                      # 服务/组件、quicklinks、themes
configuration/
  kylin-env.xml                   # KYLIN_HOME、JDK、堆、HADOOP_CONF_DIR
  kylin-properties.xml            # 端口、模式、ZK、metadata URL、HDFS 工作目录
quicklinks/quicklinks.json        # 摘要“快速链接” -> Kylin Web UI
themes/theme.json                 # SETTINGS 布局 + widgets
package/scripts/
  params.py / kylin_server.py / service_check.py
```
