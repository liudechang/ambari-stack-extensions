# Apache Kylin 5.0.5 部署记录

日期：2026-11-12
环境：Ambari 3.0.0 + BIGTOP 3.3.0 三节点 POC（node1/node2/node3）

## 结论

Kylin **5.0.5**（Apache 归档中的最新稳定版）已部署并以 Ambari 服务 `KYLIN`
注册成功：

- 服务定义：`ambari/stacks/KYLIN/`（metainfo、kylin-env、kylin-properties、
  theme、quicklinks、Python 3 脚本）
- 组件：`KYLIN_SERVER`（MASTER，node3），Ambari 状态 **1/1 STARTED**
- “软件栈与版本”列表已包含 **Kylin**
- Web UI：`http://192.0.2.13:7070/kylin/index.html`（HTTP 200）
- 登录 API：`/kylin/api/user/authentication`（HTTP 200，账号 admin / KYLIN）

## 版本与依赖

- 版本：5.0.5（Apache Attic 项目；二进制来自阿里云/清华镜像）
- 安装路径：`/data/kylin/apache-kylin-5.0.5-bin`
- JDK：`/usr/lib/jvm/java-1.8.0-openjdk`（JDK 8）
- Spark：标准 Spark 3.3.0（`repo.huaweicloud.com` 镜像），解压到
  `$KYLIN_HOME/spark`（Kylin 定制版 Spark 链接已失效）
- 元数据库：node3 本地 PostgreSQL 13（库 `kylin`，用户 `kylin/kylin`）
- 依赖：ZooKeeper（服务发现）、HDFS（工作目录 `/kylin`）

## 关键配置（conf/kylin.properties）

```
server.port=7070
kylin.server.mode=all
kylin.env.zookeeper-connect-string=ambari-node1.example.com:2181,ambari-node2.example.com:2181,ambari-node3.example.com:2181
kylin.metadata.url=kylin_metadata@jdbc,driverClassName=org.postgresql.Driver,url=jdbc:postgresql://localhost:5432/kylin,username=kylin,password=CHANGE_ME
kylin.env.hdfs-working-dir=/kylin
```

JVM：`-Xms1024m -Xmx2048m`（setenv.sh，JDK 8 兼容参数）。

## 部署过程与问题修复

1. **Kylin 5 定制 Spark 不可得**：官方下载链接已失效，archive 也未提供。
   - 使用标准 Spark 3.3.0（repo.huaweicloud.com），Kylin Server 可启动；
     Sparder/Spark 查询引擎初始化仍报错（见“已知限制”）。
2. **JDK 选择**：系统默认 JDK 17 不认 Kylin JVM 参数
   （PrintReferenceGC/PrintGCTimeStamps）。
   - 修改 bootstrap.sh 使用 `$JAVA_HOME/bin/java`，启动前 export JDK 8。
3. **classpath 缺少 Hadoop 类**：`NoClassDefFoundError: org/apache/hadoop/conf/Configuration`。
   - 将 Hadoop 3.3.6 的 hadoop-common/hadoop-auth/hadoop-hdfs 等 jar 复制到
     `$KYLIN_HOME/lib/ext`。
4. **log4j 绑定冲突**：lib/ext 中的 `slf4j-reload4j` 抢占 Kylin 的 log4j2。
   - 删除 lib/ext 中的 slf4j-reload4j/reload4j/log4j1 jar。
5. **Curator 版本冲突**：lib/ext 的 curator 5.2.0 覆盖 Kylin 自带 2.12。
   - 删除 lib/ext/curator-*.jar。
6. **ReplayWorker 刷屏**：数据源初始化失败后日志每秒刷屏（日志达数 GB）。
   - 在 `server/conf/kylin-server-log4j.xml` 中将
     `org.apache.kylin.common.persistence.transaction` 设为 OFF。
7. **HDFS 权限**：root 无法在 HDFS 根目录创建工作目录。
   - `sudo -u hdfs hdfs dfs -mkdir -p /kylin && chown root:root /kylin`。
8. **metadata 初始化**：首次启动自动创建 `kylin_metadata_*` 表；数据库需提前创建。

## Ambari 服务定义与注册

- 服务定义目录：`ambari/stacks/KYLIN/`
- REST 注册流程：创建服务 → 创建 KYLIN_SERVER 组件 → 分配 node3 →
  提交 kylin-env/kylin-properties 配置版本 → INSTALL → STARTED。
- start 脚本执行 `bash bin/kylin.sh -DskipCheck start`，并等待 7070 端口；
  若端口已监听则跳过启动（幂等）。
- 摘要“快速链接”已接入（`quicklinks/quicklinks.json`）。注意 Ambari 3.0
  要求端口属性放在 `configuration.links[].port` 对象中（2.x 的扁平格式会
  导致 `/stacks/.../quicklinks` 返回 500），链接为
  `http://ambari-node3.example.com:7070/kylin/`。

## Ambari UI：摘要 KPI / 指标页 / 热力图页

- `widgets.json`：`KYLIN_SUMMARY`（4 个 GRAPH：CPU、内存、磁盘、网络）与
  `KYLIN_HEATMAPS`（5 个 HEATMAP）；`metrics.json`：`KYLIN_SERVER` 的 AMS 主机指标
- 服务已存在，widgets.json 不会自动导入，使用
  `test/kylin-widgets/create_kylin_widgets.py` 通过 REST 创建
  widget（160-168）与 layout（403 `KYLIN_SUMMARY`、404 `KYLIN_HEATMAPS`）
- 摘要 KPI 视图：`ambari-web/app/views/main/service/services/kylin.js`
  + `templates/.../kylin.hbs`，注册到 `serviceCustomViewsMap`；
  `models/stack_service.js` 的 `hasHeatmapSection` 加入 `KYLIN`
- 无 Node 构建环境，已通过 `ambari/build/appjs-inject-es-kylin.js` +
  `patch_appjs_es_kylin.py` 注入部署的 `app.js`

摘要页“服务指标”4 项：Kylin Server 节点（started/total）、主机 CPU、
主机内存使用率、主机磁盘使用率，均来自 Ambari 组件模型与 AMS 主机指标
（不依赖 Kylin REST，服务停止时仍可显示主机指标）。

## 已知限制

- **Sparder/Spark 初始化失败**：标准 Spark 3.3.0 与 Kylin 定制版不兼容
  （日志：`Error initializing SparkContext`、`Error for initializing
  connection with hive`）。Kylin 的 SQL 查询/cube 构建功能暂不可用。
- **Hive 依赖**：集群未部署 Hive，Kylin 只能启动管理端，数据源/构建需要
  Hive 服务（或后续接入 Spark SQL 数据源）。
- **根路径 500**：访问 `/kylin/` 报
  `NoSuchMethodError: HttpServletRequest.getHttpServletMapping()`（classpath
  中 servlet-api 版本冲突）；`/kylin/index.html` 与 API 正常。
- 单机单实例，无 HA；仅供 POC 验证。

## 启停

- Ambari：服务 KYLIN → Start/Stop（KYLIN_SERVER）
- 手动：`bash bin/kylin.sh -DskipCheck start|stop`（需 export JAVA_HOME=JDK8）
- 日志：`/data/kylin/apache-kylin-5.0.5-bin/logs/kylin.log`
