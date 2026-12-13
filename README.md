# Ambari Stack Extensions

[简体中文](README.md) | [English](README.en.md)

面向 Apache Ambari 的自定义服务定义与 Ambari Web 仪表盘扩展，覆盖分析型数据库、消息队列和 Elastic 可观测性组件。

本项目把可以放入 Ambari 3.0 软件栈的服务定义整理成独立仓库，支持在 Ambari UI 中完成安装、启停、配置、服务检查、指标 Widget 和快速链接，并提供可选的 Ambari Web 服务摘要视图。

## 包含的服务

| 服务 | 版本 | 分类 |
| --- | --- | --- |
| Apache Doris | 4.1.5 | OLAP 数据库 |
| Apache Kylin | 5.0.5 | OLAP / BI |
| Apache RocketMQ | 5.5.1 | 消息队列 |
| Elasticsearch | 9.2.3 | 搜索 / 可观测性 |
| Kibana | 9.2.3 | 可视化 |
| Logstash | 9.2.3 | 数据管道 |
| Elastic APM Server | 9.2.3 | 应用性能监控 |
| Filebeat | 9.2.3 | 日志采集 |
| Metricbeat | 9.2.3 | 指标采集 |
| Heartbeat | 9.2.3 | 可用性探测 |

## 目录结构

```text
stacks/                     Ambari 服务定义
ambari-web/inject/          Ambari Web 摘要页注入脚本
ambari-web/patches/         部署环境 app.js 补丁脚本
ambari-web/views/           自定义 Ambari Web 服务视图
ambari-web/templates/       对应 Handlebars 模板
docs/                       部署与集成文档
tests/                      浏览器检查与 Widget 创建示例
tools/                      辅助脚本
```

## 环境要求

- Apache Ambari 3.0.0，服务定义面向 `BIGTOP/3.3.0` 软件栈
- Ambari 纳管主机上的 Python 3
- 各服务 README 中列出的软件包或二进制
- 只有需要自定义摘要卡片时才需要 Ambari Web 集成

服务定义不依赖 Ambari Server 源码树，直接安装到：

```text
/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/<SERVICE>/
```

然后重启 Ambari Server，在 Ambari UI 的 **Add Service** 中选择对应服务。每个服务目录下都有独立 README，包含端口、依赖和配置说明。

## Ambari Web 集成

`ambari-web/inject/` 提供浏览器端注入脚本，用于在 Ambari 服务摘要页增加自定义指标卡片。`ambari-web/patches/` 提供补丁脚本，会把注入脚本加入已部署的 Ambari Server，并修改：

```text
/usr/lib/ambari-server/web/javascripts/app.js
```

源码构建方式下，将 `ambari-web/views/` 和 `ambari-web/templates/` 中的文件复制到 Ambari Web 对应目录，并在服务摘要映射中注册视图。详细说明见 [`ambari-web/README.md`](ambari-web/README.md)。

## 安全说明

仓库中的密码统一使用 `CHANGE_ME` 占位，部署前必须替换，重点包括：

- Elasticsearch 内置用户密码
- Kylin 元数据库密码
- Ambari Web Elasticsearch 摘要页的 Basic Auth

Elasticsearch 摘要视图的可选认证信息从全局变量读取：

```js
window.ELASTICSEARCH_BASIC_AUTH = 'user:password';
```

未设置时不会发送 `Authorization` 头，仅适用于关闭 Elasticsearch 安全认证的环境。请勿提交真实密码、集群 Token 或私钥。

## 测试

`tests/` 下的脚本来自实验环境，用于验证服务定义和 Ambari UI，不是开箱即用的 CI 测试：

- `ambari-ui/`：Playwright 页面、摘要卡片、热力图和快速链接检查
- `*-widgets/`：Ambari 指标 Widget 创建脚本
- `es-hadoop/`：Elasticsearch/Hadoop/Spark 集成冒烟测试

运行前需要修改 Ambari 地址、账号密码、服务主机名和端口。脚本中使用 `192.0.2.x` 作为文档示例地址。

## 兼容性

- 服务定义基于 Ambari Python resource management API，目标路径为 Bigtop 3.3.0。
- Elastic 组件按 9.x 包布局编写。
- Doris、Kylin、RocketMQ 按上表版本验证。
- Ambari Web 的 `app.js` 补丁针对 Ambari 3.0.0；应用到其他 Ambari 版本前请先核对替换模式。

## 许可证

Apache License 2.0，详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
