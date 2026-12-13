# RegPilot · 监管报送项目实施工作台（SDD v32.0 商业银行监管实施全景平台）

面向商业银行监管报送项目（1104 / EAST 5.0 / 人行金融基础数据 / 新CAR / IMAS / 二代征信）驻场实施团队的全链路 AI Agent 工作台，采用 **服务端安全沙箱（Server Sandbox） + 客户端桌面办公智能体（Desktop Client）** 双端隔离架构，提供 **65+ 生产级 OpenAPI 接口** 与 **13 份 SDD Agent YAML 契约**。

## v13.0 ~ v32.0 银行专家 20 轮演进全景（4 大发布列车）
- **列车 1 · 监管核心指标算法引擎（v13–v17）**：1104 G14 大额风险暴露集中度红线监测（15% 一级资本净额红线）、G21 流动性期限缺口与 LCR 覆盖率测算、G11 五级分类与 IFRS9 预期信用损失拨备覆盖率、关联方与 LGFV 集团授信穿透、6 期历史趋势 Z-Score 异动检测。
- **列车 2 · 高级数据治理与安全画像（v18–v22）**：SQL `CREATE TABLE` DDL 反向解析自动生成 Mapping 骨架、DuckDB 任意表字段级空值率/基数数据画像剖析、监管标准指标公式库、JR/T 0197 金融数据安全分级分类 PII 扫描、多期数据质量得分趋势追踪。
- **列车 3 · 报送运营与监管互动闭环（v23–v27）**：监管退回校验回执智能解析并一键自动创建缺陷工单、多币种外币折人民币（FX）牌价核对、不可篡改 SHA-256 报送历史归档库、飞书/企业微信告警卡片负载预览、监管问询函智能拟稿与 `.docx` 正式复函一键导出。
- **列车 4 · 高层汇报、快捷体验与工程收口（v28–v32）**：银行行领导 8 页高层决策汇报大纲（Executive Steering Deck）、实施团队效能与 AI 提效指标看板、全局 `Cmd+K` / `Ctrl+K` 命令面板（`CommandPalette`）、一键沙箱演示环境重置（`POST /api/sandbox/reset`），以及覆盖全部 20 轮能力的端到端 Pytest/Vitest 契约验证。

## v9.0 ~ v12.0 商业金融工作台与专家套件
- **v9.0 交付批次核对中心 & 差异证据侧栏**：极简蓝白商业金融视觉，按「交付批次」管理 5 大 KPI 与进度条、差异明细/汇总/规则/复测变化/验收清单 5 视图，以及右侧固定「差异证据」抽屉（值对比、来源、AI 诊断、关联工单与一键闭环）。
- **v10.0 监管码表字典库 / 总分试算核对 / 报送 SLA 日历**：无缝融合 421+ 套监管码表与 `CASE WHEN` 片段复制、总账科目 vs 明细汇总试算平衡核对、2026–2027 监管报送倒计时预警日历。
- **v11.0 ETL 静态规范审查 (Linter) / 仿真脱敏造数工厂 / 行政处罚判例库**：9 大银行数仓 SQL 静态避坑审查打分、可配置缺陷率的脱敏 `.csv`/`.sql` 测试集生成器、高频监管行政处罚判例知识库。
- **v12.0 投产割接 Runbook & 现场错误码 SOP 排查手册**：交互式 6 步银行投产割接清单（支持一键导出 Word 投产方案 `.docx`）及 EAST 5.0 / 1104 退回错误码排查手册。

## v8.0 信创企业级核心升级
- **多方言生产级 ETL 编译器 & 调度编排生成**：一键切换 `Hive/SparkSQL`、`GaussDB/PG`、`Oracle/达梦DM8`、`DuckDB` 四大数仓方言，并自动生成配套 **Airflow Python DAG** 或 **DolphinScheduler JSON** 调度脚本。
- **外部监管报文逆向体检 & 新旧报文端到端对账**：支持上传行方旧系统导出的 EAST 5.0 `|$|` `.txt` 或 1104 `G01.xml`，自动体检格式错位并与新集市 RPT 逐行验收比对。
- **AI 项目工作量估算 & WBS 里程碑甘特排期**：基于真实表量与缺口字段测算 6 阶段人天，交互调整团队规模并一键导出标准 Excel 排期表 (`.xlsx`)。
- **多角色 RBAC 审批隔离 & SHA-256 哈希链审计报告**：支持 PMO / 行方科技部审批人 / ETL 研发 / QA 测试四角色权限切换，强制隔离高危生产部署签批权，并支持一键导出防篡改审计证据报告 (`.docx`/`.json`)。

## v7.0 超级交付效率利器
- **AI 自然语言监管问数（NL2SQL）**：输入中文监管业务问题，自动生成带业务注释的只读 DuckDB SQL、安全脱敏执行，并支持一键沉淀为永久自定义检核规则。
- **交互式 SVG 三层血缘图谱 & 交付就绪度仪表盘**：首页实时呈现可点击的 `ODS → RDM → RPT` 拓扑图（缺陷红点直达修复）与五维 0~100 交付就绪度评分。
- **银行分部门业务调研访谈提纲生成器**：自动扫描缺口字段并按银行 6 大业务/科技部门聚类生成《业务调研访谈提纲与缺口确认表》（支持一键导出 Word `.docx`）。
- **一键打包全套 8 合 1 项目交付大礼包 (`.zip`)**：单次点击打包 BRD/IT-Mapping/UAT报告/项目周报/访谈提纲 Word、Mapping/差异清单 Excel、EAST5/1104/金数标准报送包、生产部署脚本与审计账本。

## v5.0 生产级最后一公里能力
- **标准监管报送报文生成 & 终极格式质检**：一键产出 EAST 5.0 `|$|` 分隔 `.txt` + SHA256 `manifest.xml` + 1104 `G01.xml` + 人行金数 `DKMX.csv` 标准报送压缩包 (`.zip`)，内置分隔符污染、空值与 GB18030/UTF-8 编码质检。
- **外部目标库 Schema 嗅探 & Mapping-to-DB 探活校验**：支持内置 DuckDB / 外部 SQLite / PostgreSQL(达梦PG兼容) 物理表结构嗅探，自动核验 IT-Mapping 源表与源字段真实存在性。
- **多项目空间管理 & 实施缺陷工单闭环看板**：支持多银行项目空间切换与四状态工单流转（待定位 → 研发修复 → 待行方确认 → 已闭环），持久化至 SQLite 并自动汇总入项目周报。
- **Docker Compose 私有化容器部署 & Electron 桌面打包**：内置 `docker-compose.yml`（支持 Nginx SSE 零缓冲反代）与 `electron-builder` macOS/Windows 打包配置。

### Docker Compose 一键私有化部署
```bash
docker compose up --build -d
```

## v3.0 / v4.0 企业级实战能力
- **企业级真实 IT-Mapping 目录引擎（本地挂载 · 隐私不出本机）**：秒级解析百张 17~19 列银行生产级 RDM Mapping CSV、`代码目录.csv`、`DS字典映射.csv` 与 `预约访谈*.csv`，生成跨制度引用矩阵与字段覆盖率。
- **DS 字典自动编译 & 按制度批量出包 (`.zip`)**：自动将源→目标码值映射编译为 `CASE WHEN` 注入生产级 ETL SQL，一键打包下载指定制度全部 `.sql` 脚本与 `gap_report.xlsx` 缺口清单。
- **AI 缺口智能补全推荐引擎**：基于已映射标杆表知识索引与 DS 字典，为未映射字段生成带置信度的推荐源表/源字段/加工逻辑，支持单条与批量一键采纳。
- **ODS/DWD 源表变更影响反查（Impact Analysis）**：输入任意源表或字段，秒级穿透下游受影响的 RDM 模型表与监管报表清单。
- **SQLite 本地持久化工作区**：自动保存挂载目录、AI 采纳映射记录与审计账本至本地 `.regpilot_state.db`，重启无缝恢复。

## v2.0 新增核心特性
- **方向 A（真实办公文件闭环）**：支持上传本地 Word (`.docx`) / TXT 监管发文实时解析、IT-Mapping 在线编辑与 DuckDB SQL Diff Dry-Run 试跑、上传本地 CSV/Excel 双文件动态全量对账，以及真实导出标准 `.docx`（交付文档/项目周报）与 `.xlsx`（IT-Mapping/差异清单）。
- **方向 B（多 Agent 端到端编排流水线）**：内置 `Policy-to-Deploy` 12 节点可视化 DAG 编排画布，高危节点自动挂起等待 HITL 签批后继续；推理引擎支持 OpenAI-compatible 多轮 Function/Tool Calling。
- **方向 C（受控 SQL 探查台 & SSH 故障自愈演练）**：内置只读脱敏 SQL 沙箱终端（强拦截 DDL/DML 写操作）、SSH 部署故障注入演练（端口冲突/磁盘满/Flyway 校验冲突）+ AI 根因诊断，以及一键生成 `deploy.sh` 与 `ansible-playbook.yml`。
- **方向 D（GitHub Actions SDD CI 门禁）**：`.github/workflows/sdd-ci.yml` 自动校验 13 份 Agent YAML 契约、服务端全套 Pytest 与客户端 TypeScript/Vite 构建。

## 核心架构
- **`specs/`**：SDD 单一事实来源（2 份领域元数据/跨制度 YAML + 13 份专项 AI Agent YAML 契约），服务端启动时直接加载执行，客户端内置“SDD 规范契约浏览器”实时检视。
- **`server-sandbox/`**：Python FastAPI 服务端安全沙箱，内置 DuckDB 三层数仓沙箱（ODS/RDM/RPT 及 5 类预置真实业务缺陷）、ETL 与造数引擎、比对/归因/合规/跨制度校验引擎、SQLite 不可篡改审计账本、HITL 一次性令牌安全门禁，以及虚拟内网集群/Paramiko 双模 SSH 远程部署执行器。
- **`desktop-client/`**：React + TypeScript + Vite + Tailwind CSS 桌面级工作台（附带 `electron/main.cjs` 桌面应用壳），覆盖全部 13 项监管报送实施能力与常驻 Office Copilot 抽屉。

## 一键启动
```bash
chmod +x scripts/dev.sh
./scripts/dev.sh
```
启动后访问：`http://127.0.0.1:5173`（服务端沙箱 API 文档位于 `http://127.0.0.1:8000/docs`）。

## 运行测试
```bash
# 服务端全套单测与 E2E 测试
cd server-sandbox && PYTHONPATH=. .venv/bin/pytest -v

# 客户端类型检查与生产构建
cd desktop-client && npm run build
```
