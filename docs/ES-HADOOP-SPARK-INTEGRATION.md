# Elasticsearch-Hadoop（es-hadoop）与 Spark 集成

日期：2026-11-18
环境：Ambari 3.0.0 + BIGTOP 3.3.0；Spark 3.3.0（Kylin 自带）；Elasticsearch 9.2.3

## 结论

es-hadoop 已与 Spark 3.3.0 集成并完成端到端验证：

- 库：`elasticsearch-spark-30_2.12-9.2.3.jar`（约 2.1 MB，华为 Maven 镜像）
- Spark：`/data/kylin/apache-kylin-5.0.5-bin/spark`（Spark 3.3.0 / Scala 2.12.15 / JDK 8）
- 作业：`test/es-hadoop/es_spark_poc.py`
- 验证：
  - Spark 读取 ES 索引 `poc-index`（1 条）
  - Spark 写入 ES 新索引 `spark-es-poc`（1 条，`_source` 为原文档）

## 产物

| 产物 | 版本 | 大小 | 地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| es-hadoop Spark 3 Scala 2.12 | 9.2.3 | 约 2.1 MB | https://repo.huaweicloud.com/repository/maven/org/elasticsearch/elasticsearch-spark-30_2.12/9.2.3/elasticsearch-spark-30_2.12-9.2.3.jar | `/data/elasticsearch/es-hadoop/elasticsearch-spark-30_2.12-9.2.3.jar` |
| 测试作业 | — | — | 本仓库 `test/es-hadoop/es_spark_poc.py` | `/data/elasticsearch/es-hadoop/es_spark_poc.py` |

## 关键配置（NAT/跨网段）

es-hadoop 默认会通过 Elasticsearch 的节点信息做**节点发现**，在本 VirtualBox 环境中
ES 发布的是 NAT 地址 `198.51.100.15:9200`，导致连接失败；而仅禁用 discovery
（`es.nodes.discovery=false` + `es.nodes.client.mode=true`）会报
`No data nodes with HTTP-enabled available`。

正确做法是 **WAN-only 模式**：

```python
opts = {
    "es.nodes": "ambari-node2.example.com",
    "es.port": "9200",
    "es.nodes.wan.only": "true",
    # ES 已启用 X-Pack Security（2026-11-18 起）
    "es.net.http.auth.user": "elastic",
    "es.net.http.auth.pass": "CHANGE_ME",
}
```

该模式直接使用 `es.nodes` 指定地址，跳过节点发现与 HTTP 节点能力检查，
适用于 NAT、代理、跨网段或云环境。

## 运行方式（local 模式）

```bash
export JAVA_HOME=/usr/lib/jvm/java-1.8.0-openjdk
/data/kylin/apache-kylin-5.0.5-bin/spark/bin/spark-submit \
  --master local[1] \
  --driver-memory 512m \
  --jars /data/elasticsearch/es-hadoop/elasticsearch-spark-30_2.12-9.2.3.jar \
  /data/elasticsearch/es-hadoop/es_spark_poc.py
```

当前 POC 使用 local 模式验证；如需 YARN 模式：

```bash
export HADOOP_CONF_DIR=/etc/hadoop/conf
spark-submit --master yarn --deploy-mode client \
  --driver-memory 512m --executor-memory 512m \
  --num-executors 1 --executor-cores 1 \
  --jars /data/elasticsearch/es-hadoop/elasticsearch-spark-30_2.12-9.2.3.jar \
  /data/elasticsearch/es-hadoop/es_spark_poc.py
```

（YARN 模式需确保 NodeManager 有可用内存；当前三节点 POC 内存较紧。）

## 验证

```bash
# Spark 输出
=== count === 1
=== write done: spark-es-poc ===

# ES 侧
curl -u elastic:'CHANGE_ME' -s 'http://192.0.2.12:9200/_cat/indices/spark-es-poc?format=json'
curl -u elastic:'CHANGE_ME' -s 'http://192.0.2.12:9200/spark-es-poc/_search?pretty'
# docs.count = 1, _source: {"from":"ambari-poc","message":"hello elasticsearch"}
```

## 用途

- Spark 批处理结果写入 ES，供 Kibana 仪表盘/搜索
- 以 ES 为数据源做 Spark SQL 分析（与现有 HDFS/YARN 生态结合）
- 与已部署的 Logstash/Metricbeat/APM 数据（`logstash-*`、`metricbeat-*`、
  `traces-apm-*`）互通

## 已知限制

- 本次为 local 模式验证；YARN 模式需按集群资源调整 executor 内存。
- es-hadoop 9.2.3 与 ES 9.2.3 配套；其他版本需对应 jar（如 Spark 2 用
  `elasticsearch-spark-20_2.11`）。
