# Logstash 9.2.3 — Ambari 服务定义

本目录是 Logstash 的 Ambari stack service definition，**不包含二进制安装包**。

- Ambari 服务名：`LOGSTASH`
- 版本：**9.2.3**（与 Elasticsearch 一致）
- 组件：`LOGSTASH_SERVER`（MASTER）：node3
  - 9600：监控/API
  - 5044：Beats 输入
  - 5000：TCP JSON 输入（示例）
- 运行用户：`logstash`
- 输出：Elasticsearch `http://ambari-node2.example.com:9200`
- 部署记录：[`ambari/build/KIBANA-LOGSTASH-DEPLOY.md`](../../build/KIBANA-LOGSTASH-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Logstash（linux-x86_64，自带 JDK） | 9.2.3 | 约 418 MB | <https://mirrors.huaweicloud.com/logstash/9.2.3/logstash-9.2.3-linux-x86_64.tar.gz> | `/data/logstash/logstash-9.2.3-linux-x86_64.tar.gz` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/LOGSTASH/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/LOGSTASH/` |

下载与解压：

```bash
mkdir -p /data/logstash && cd /data/logstash
curl -fL --retry 3 -O https://mirrors.huaweicloud.com/logstash/9.2.3/logstash-9.2.3-linux-x86_64.tar.gz
tar xzf logstash-9.2.3-linux-x86_64.tar.gz
```

## 部署摘要

1. 解压到 `/data/logstash/logstash-9.2.3`；脚本创建 `logstash` 用户与目录。
2. 生成 `config/logstash.yml`（9600、path.data/logs、pipeline.workers）与
   `config/poc-pipeline.conf`：

```
input {
  beats { port => 5044 }
  tcp   { port => 5000  codec => json_lines }
}
output {
  elasticsearch {
    hosts => ["http://ambari-node2.example.com:9200"]
    index => "logstash-%{+YYYY.MM.dd}"
  }
  stdout { codec => rubydebug }
}
```

3. 通过 Ambari REST 注册 → INSTALL → STARTED。
4. 访问：`http://ambari-node3.example.com:9600/`（摘要快速链接：Logstash API）。

测试：

```bash
printf '{"message":"hello logstash"}\n' > /dev/tcp/ambari-node3.example.com/5000
curl -s 'http://ambari-node2.example.com:9200/logstash-*/_search?q=hello&pretty'
```

Ambari UI：

- 摘要“服务指标”：Logstash Server 节点、主机 CPU、主机内存、主机磁盘
- 指标页：4 个 GRAPH（CPU/内存/磁盘/网络）
- 热力图页：5 个 HEATMAP
- widget/layout：`LOGSTASH_SUMMARY`（503）、`LOGSTASH_HEATMAPS`（504）

## Security（ES 启用后）

ES 启用 X-Pack Security 后，Logstash 输出使用 `logstash_internal` / `CHANGE_ME`
（`logstash-site/elasticsearch_username`、`elasticsearch_password`），角色 `logstash_writer`
可写 `logstash-*`、`poc-*`。Beats 输入端口 5044 未启用 TLS/认证（仅内网 POC）。

## 服务定义结构

```text
metainfo.xml / configuration/{logstash-env,logstash-site}.xml
quicklinks/quicklinks.json / themes/theme.json
widgets.json / metrics.json
package/scripts/{params.py,logstash_server.py,service_check.py}
```
