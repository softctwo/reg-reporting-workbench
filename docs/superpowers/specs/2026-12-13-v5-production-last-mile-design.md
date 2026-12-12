# RegPilot v5.0 迭代 SDD 系统规格说明书（生产级交付最后一公里）

- **版本**：v5.0
- **创建日期**：2026-12-13
- **迭代范围**：
  1. **外部数据库连接器 & Mapping-to-DB Schema 探活校验**：支持对内置 DuckDB 沙箱、本地/远程 SQLite 以及 PostgreSQL/MySQL（可选驱动）进行表结构元数据嗅探，自动核验 IT-Mapping 源表与源字段在目标库中是否真实存在。
  2. **监管报送报文生成器 & 终极格式质检**：将 `RPT` 报送表打包为标准 **EAST 5.0 `|$|` 分隔 `.txt` + `manifest.xml` 校验清单 + 1104 `G01.xml` + 人行金数 `DKMX.csv`** 压缩包 (`.zip`)，出包前执行分隔符污染、换行符异常、空值与编码质检。
  3. **多项目空间管理 & 实施缺陷工单闭环看板**：支持多家银行项目空间创建与切换；将测试/比对/合规/归因缺陷沉淀为四状态流转工单（`OPEN` → `IN_PROGRESS` → `BANK_REVIEW` → `CLOSED`），持久化至 SQLite 并自动汇总进项目周报。
  4. **Docker Compose 企业私有化部署 & Electron 桌面打包配置**：提供服务端/前端多阶段 `Dockerfile`、`nginx.conf`（SSE 零缓冲反代）、`docker-compose.yml` 与 `electron-builder` 打包配置。
