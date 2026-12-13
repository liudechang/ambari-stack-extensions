# Apache Doris 4.1.5 — Ambari 服务定义

本目录是 Doris 的 Ambari stack service definition（metainfo、配置、theme、widgets、
Python 3 脚本），**不包含二进制安装包**。安装包需按下面的地址下载后放置到虚拟机。

- Ambari 服务名：`DORIS`
- 版本：**4.1.5**
- 组件：
  - `DORIS_FE`（Doris Frontend）：node2，8030（Web UI）/ 9030（MySQL 协议）/ 9010 / 9020
  - `DORIS_BE`（Doris Backend）：node3，18040（Web）/ 9060（be_port）/ 9050 / 8060
- 详细部署记录：[`ambari/build/DORIS-DEPLOY.md`](../../build/DORIS-DEPLOY.md)

## 安装产物

| 产物 | 版本 | 大小 | 下载地址 | 虚拟机路径 |
| --- | --- | --- | --- | --- |
| Doris 二进制（x64，含 FE+BE） | 4.1.5 | 约 4.1 GB | <https://apache-doris-releases.oss-cn-beijing.aliyuncs.com/apache-doris-4.1.5-bin-x64.tar.gz> | `/data/doris-pkg/apache-doris-4.1.5-bin-x64.tar.gz` |
| JDK（FE 运行） | 17 | — | OS 仓库：`dnf install -y java-17-openjdk` | `/usr/lib/jvm/java-17-openjdk` |
| MySQL 客户端（端到端验证） | — | — | OS 仓库：`dnf install -y mariadb` | `/usr/bin/mysql` |
| Ambari 服务定义 | 本目录 | — | 本仓库 `ambari/stacks/DORIS/` | `/var/lib/ambari-server/resources/stacks/BIGTOP/3.3.0/services/DORIS/` |

POC 实际文件的 SHA-256：

```text
32d96ebc61a8fd834497c07928acec83714ef6cdcc0ecd48745eb5dcb5380413  apache-doris-4.1.5-bin-x64.tar.gz
```

下载与校验：

```bash
mkdir -p /data/doris-pkg
curl -fL --retry 3 -o /data/doris-pkg/apache-doris-4.1.5-bin-x64.tar.gz \
  https://apache-doris-releases.oss-cn-beijing.aliyuncs.com/apache-doris-4.1.5-bin-x64.tar.gz

echo "32d96ebc61a8fd834497c07928acec83714ef6cdcc0ecd48745eb5dcb5380413  /data/doris-pkg/apache-doris-4.1.5-bin-x64.tar.gz" \
  | sha256sum -c -
```

## 部署摘要

1. 在 node1 解压到 `/data/doris/apache-doris-4.1.5-bin-x64`，把 `fe/` 分发到 node2、
   `be/` 分发到 node3（4.1 GB 包为 FE+BE 合并包）。
2. 系统要求：
   - BE 需要 **AVX2**（VirtualBox 需关闭 Hyper-V 使用 VT-x，否则 `Illegal instruction`）
   - BE 要求关闭 swap、`vm.max_map_count=2000000`、`nofile 655350`
   - FE 使用 JDK 17；node3 的 8040 与 NodeManager 冲突，BE Web 端口改为 18040
3. 通过 Ambari REST 注册：创建服务 → 创建 `DORIS_FE`/`DORIS_BE` 组件 → 分配主机 →
   提交 `doris-env`/`fe`/`be` 配置 → INSTALL → STARTED。
4. 验证：

```bash
mysql -h127.0.0.1 -P9030 -uroot -e 'SHOW BACKENDS\G'
mysql -h127.0.0.1 -P9030 -uroot -e "CREATE DATABASE poc_db; ..."
```

以上完整步骤、内存配置与踩坑修复见
[`DORIS-DEPLOY.md`](../../build/DORIS-DEPLOY.md)。

## 服务定义结构

```text
metainfo.xml                      # 服务/组件、quicklinks、themes
configuration/
  doris-env.xml                   # 安装目录、用户、JDK、堆/内存、数据目录
  fe.xml                          # FE 端口与参数
  be.xml                          # BE 端口、存储、内存限制
themes/theme.json                 # SETTINGS 布局 + widgets（19 个属性）
widgets.json                      # DORIS_SUMMARY（6 图）+ DORIS_HEATMAPS（5 图）
metrics.json                      # AMS 主机指标元数据
role_command_order.json           # 组件启动顺序依赖
package/scripts/
  params.py / doris_fe.py / doris_be.py / service_check.py
```
