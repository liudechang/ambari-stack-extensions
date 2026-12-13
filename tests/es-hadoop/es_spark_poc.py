from pyspark.sql import SparkSession

ES_NODES = "ambari-node2.example.com"
ES_PORT = "9200"

spark = SparkSession.builder.appName("es-hadoop-poc").getOrCreate()

base_opts = {
    "es.nodes": ES_NODES,
    "es.port": ES_PORT,
    "es.nodes.wan.only": "true",
    "es.net.http.auth.user": "elastic",
    "es.net.http.auth.pass": "CHANGE_ME",
}

# 从 Elasticsearch 读取测试索引 poc-index
df = (
    spark.read.format("es")
    .options(**base_opts)
    .load("poc-index")
)
print("=== schema ===")
df.printSchema()
print("=== rows ===")
df.show(truncate=False)
print("=== count ===", df.count())

# 写入新索引 spark-es-poc
(
    df.write.format("es")
    .options(**base_opts)
    .mode("overwrite")
    .save("spark-es-poc")
)
print("=== write done: spark-es-poc ===")

spark.stop()
