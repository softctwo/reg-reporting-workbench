# RegPilot 4.0 · 监管报送项目实施工作台（SDD v150.0 LTS 长期支持旗舰版）

面向商业银行监管报送项目（1104 / EAST 5.0 / 人行金融基础数据 / 新CAR / IMAS / 二代征信）驻场实施团队的全链路 AI Agent 工作台，采用 **服务端安全沙箱（Server Sandbox） + 客户端桌面办公智能体（Desktop Client）** 双端隔离架构，提供 **230 个生产级 OpenAPI 接口**、**SQLite 持久化用户与防爆破锁定**、**报送前五维预检绿码合格证**、**银行监管领域三层 ASR 增强与 LoRA 微调套件**、**离线 Docker Compose / 信创 ARM64 K8s Helm / Electron 桌面打包** 与 **13 份 SDD Agent YAML 契约**。

## 快速启动（v150.0 LTS）
```bash
make dev      # 一键拉起后端沙箱 (8000) + 前端工作台 (5173)
make test     # 全量后端 27 Pytest + 前端 13 Vitest
make smoke    # 环境体检 CLI + 真进程 uvicorn 端到端冒烟验收
```
> 银行现场 PoC 演示指南见：[docs/BANK_POC_PLAYBOOK.md](docs/BANK_POC_PLAYBOOK.md)

## 标准产品发版交付文档（v150.0 LTS）
全部 8+1 套标准产品发版文档位于 `docs/release-v150/`（运行 `make release-docs` 一键批量生成 9 份 Word `.docx` 与 `.zip` 总包）：
- [01 发版说明 (Release Notes)](docs/release-v150/01_RELEASE_NOTES_v150_LTS.md)
- [02 产品白皮书与系统技术架构说明书](docs/release-v150/02_PRODUCT_WHITEPAPER_AND_ARCHITECTURE.md)
- [03 用户操作手册](docs/release-v150/03_USER_OPERATION_MANUAL.md)
- [04 私有化部署与运维手册](docs/release-v150/04_DEPLOYMENT_AND_OPS_MANUAL.md)
- [05 安全合规与等保 2.0 三级自查说明书](docs/release-v150/05_SECURITY_AND_COMPLIANCE_WHITEPAPER.md)
- [06 OpenAPI 接口集成与二次开发指南 (230 接口)](docs/release-v150/06_API_INTEGRATION_GUIDE.md)
- [07 发版测试与质量验收报告 (QA Sign-Off)](docs/release-v150/07_TEST_AND_ACCEPTANCE_REPORT.md)
- [08 标准产品发版交付物总清单 (BOM)](docs/release-v150/08_RELEASE_DELIVERY_MANIFEST.md)
- [附加：商业银行 5 分钟 PoC 黄金演示剧本](docs/BANK_POC_PLAYBOOK.md)

## v141.0 ~ v150.0 LTS · RegPilot 4.0 架构提纯与现场零摩擦交付
- **架构彻底瘦身**：将 `core_productivity.py` 文档与交付工厂拆离为 `CoreProdDeliveryMixin`，主文件缩减近半。
- **首页视觉减负与 PoC 动线**：首页重塑为 6 大清晰 Tab（底部重型工具收拢至 Tab ⑥「实战直通车 & 报送绿码」），新增可收起的「5 分钟银行 PoC 黄金演示引导条」。
- **CI 真进程冒烟门禁**：`.github/workflows/sdd-ci.yml` 正式接入 `regpilot_doctor.py` 与 `smoke_e2e.py` 真进程端到端冒烟验证。

## v121.0 ~ v140.0 GA · RegPilot 3.0 四大工程收官
- **工程一（v121–v125）· 持久化账号安全 & 前端实战补全**：SQLite 持久化用户库（动态建号、自助改密、禁启用、5 次输错自动锁定 15 分钟 HTTP 423）、企业 LDAP/企微/IAM SSO 适配层；前端正式上线 **双 CSV 真实大表主键对账台** 与 **交互式 ASR 语料并排校对台**。
- **工程二（v126–v130）· 报送前五维预检绿码 & 窗口指挥大屏**：上传监管专网前一键跑完主键唯一/非空/精度非负/国标码值/总分勾稽五维硬检核并颁发带 SHA-256 编号的《准予报送绿码合格证》；提供城商行/农商行同业基准对标与四大制度窗口期倒计时红黄绿灯大屏。
- **工程三 & 四（v131–v140 GA）· 桌面打包、环境自检 CLI 与真进程冒烟验收**：交付 `desktop-client/electron-builder.yml`（macOS `.dmg` / Windows `.exe`）、`scripts/regpilot_doctor.py` 现场环境体检 CLI、`scripts/smoke_e2e.py` 真进程 `uvicorn` 端到端冒烟验收脚本。

## v106.0 ~ v120.0 GA · RegPilot 2.0 战役二 ~ 四全链路收官
- **战役二（v106–v110）· 真驱动实装**：远程 HTTP ASR（`REGPILOT_ASR_URL`）真实推理调用与热词透传；外部 SQLite/DuckDB 只读 DSN 真实探活连接；前端补齐双 CSV 大表对账与语料校对闭环。
- **战役三（v111–v115）· 极简 6 大工作区与强合规治理**：`SidebarNav` 正式精简为 6 大旗舰主工作区（经典单点 Agent 工具默认折叠）；落地商业银行**四级报送审批流**（经办 → 部门复核 → 风控终审 → 行领导签发）、**跨期指标异动自动归因与说明函 `.docx`**、**智能 SQL 性能与索引 DDL 顾问**。
- **战役四（v116–v120 GA）· 可观测性与信创 K8s 商业化交付**：内置 Prometheus `/api/metrics` 指标暴露、等保 2.0 三级 6 项自查接口（`/api/ops/security-selfcheck`），并在 `deploy/helm/regpilot/` 交付适配鲲鹏 ARM64 / x86_64 的信创 K8s Helm Chart 清单。

## v101.0 ~ v105.0 RegPilot 2.0 战役一（金融级安全与运维底座）
- **v101.0 金融级账号体系与 HS256 JWT 鉴权**：PBKDF2-SHA256 加盐哈希 + 标准三段式 JWT 签发与验签，后端中间件优先信任签名 JWT（伪造返回 401，无法通过伪造 Header 绕过 RBAC）。
- **v102.0 轻量级异步后台任务引擎（Job Queue）**：线程池异步执行大任务（血缘穿透扫描、Auto-Pilot 跑批等），实时追踪进度百分比与耗时，彻底消除长耗时网关超时。
- **v103.0 ~ v104.0 SQLite 热备快照/灾备恢复 & SHA-256 审计 CSV 导出**：原生 `sqlite3.backup` 热备与 PMO 专属一键秒级回滚；导出带 SHA-256 完整性防篡改尾行签名的等保审计底稿。
- **v105.0 前端等保认证与异步运维中心**：顶部栏一键打开 JWT 登录、异步任务队列与热备恢复浮窗，自动将 Bearer Token 透传至全部 API 请求。

## v89.0 ~ v100.0 GA 里程碑（Phase 2 ~ Phase 4 全链路收官）
- **v89.0 ~ v92.0 · 深度 AI 与语音引擎**：双模 LLM 结构化语义访谈抽取（支持 OpenAI/DeepSeek/vLLM 与离线确定性引擎无缝切换）、`.wav/.mp3/.m4a` 会议录音元数据热词转写流水线、统一本地 RAG 跨库判例/过程资产/避坑检索、交互式 ASR 金标准语料校对与词典反哺闭环。
- **v93.0 ~ v96.0 · 银行生产实战最后一公里**：免登录 Token 鉴权的独立分行补录 Web 门户（`/?branch_portal=LDG-001&token=...`）、外部数据库只读限流采样 DQ 探活、双 CSV 真实大表主键对齐对账引擎、监管修订发文六层血缘穿透影响评估。
- **v97.0 ~ v100.0 GA · 私有化交付正式版**：`deploy/` 目录提供银行内网 5 分钟离线 `docker-compose.yml` + Nginx 一键私有化部署包与离线镜像迁移指南，全仓 **24/24 Pytest** + **11/11 零警告 Vitest** + **Vite 生产构建**全绿门禁。

## v85.0 ~ v88.0 Phase 1 架构瘦身与企业安全底座
- **v85.0 后端路由与核心引擎模块化拆分**：将 `routes.py` 拆出 `app/api/routers/core_prod_router.py` 与 `specialized_router.py`，将 `core_productivity.py` 高阶扩展抽离为 `CoreProdExtensionsMixin`，158+ 路由 100% 向后兼容。
- **v86.0 前端旗舰视图拆分与测试加固**：拆出 `AsrWorkbenchPanel.tsx` 与 `TopStatusBanners.tsx` 独立子组件，Vitest 用例扩充至 9/9 零警告通过。
- **v87.0 多银行项目空间隔离**：基于 `ContextVar` + `X-RegPilot-Project-Id` 请求头实现 SQLite 状态按银行项目彻底隔离，顶部栏支持实时切换不同银行实施空间。
- **v88.0 后端强制 RBAC 权限拦截中间件**：在 FastAPI 中间件层按 `X-RegPilot-Role` 对生产 HITL 审批、补录台账风控签批、沙箱重置实施 403 硬拦截与 `RBAC_DENIED` 审计留痕。

## v60.0 ~ v84.0 监管实施五大核心生产力引擎（默认首页直达）
- **🚀 一键自治跑通五大引擎（Auto-Pilot）**：单次点击自动贯通「访谈抽 Mapping + Schema 探活 + ETL 直出 → 发文编译 SQL 规则并派单 → 五维差异定性 + 补录台账物化消差归零 → 过程资产自动沉淀 → 周报与 ROI 战果汇总」，并支持一键生成《投产上线总评与移交档案.docx》与补录台账 RDM 幂等去重融合 SQL。
- **① 需求访谈 → ASR 元数据错字纠偏与 Whisper LoRA 微调套件 (v82) → 高准确度 IT-Mapping → 物理 Schema 探活 → 多方言 ETL 直出**：支持数仓元数据热词表（Whisper `initial_prompt` / FunASR `hotwords.txt`）、音近错听自动纠偏（如 `欧迪斯考龙→ods_core_loan`、`意思特5.0→EAST 5.0`）、金标准微调语料 `.jsonl` 与 LoRA 微调脚本导出；支持按说话人转写稿解析、上传 `.docx`/`.txt` 访谈纪要，导出《业务口径二次澄清确认单.docx》，并一键直出四方言生产级 ETL SQL。
- **② 监管发文 → 校验规则编译、SQL 脚本导出与数据治理闭环**：输入监管发文条款，AI 自动编译可执行 DuckDB SQL 检核规则并立即沙箱跑批，支持一键导出可落地 `.sql` 检核脚本包与三路径治理派单。
- **③ 数据测试差异五维定性、根因智能分流派单 & 专用补录台账 Excel 双向闭环**：精准区分 **历史报送报错 / 系统加工逻辑错 / 人为考核调表 / 线下手工台账缺失 / 切日时点差异**，支持一键按根因智能分流派单（自动跳过仅需报备的历史错报）、导出《监管局正式说明函.docx》；针对线下手工台账缺失，支持建表 DDL、Excel 模板导出/批量回传导入并物化 DuckDB 实时归零差异。
- **④ 项目过程资产沉淀与跨项目导入/导出复用中心**：一键沉淀标杆 Mapping、发文规则包、差异归因判例与补录台账模板，支持标准化 `.json` 跨项目资产包导入/导出与复用次数自动累加。
- **⑤ AI 交付文档工厂（6 合 1 `.zip` 打包 + 一页纸周报速报 + ROI 看板）**：一键生成 6 大核心项目交付 Word 文档（支持单篇下载或 6 合 1 `.zip` 打包）与行方领导一页纸实施周报速报，实时量化 AI 提效 ROI。

## v33.0 ~ v52.0 专项制度与工程治理 20 轮演进（4 大发布列车）
- **列车 1 · 银行专项监管制度深度计算（v33–v37）**：新资本办法（新 CAR / 巴塞尔 III）权重法 RWA 与资本充足率测算、人行金数 & LPR 加权利率定价倒挂监测、二代征信报文段结构校验与异议核查、绿色金融（G44/G4A）与普惠小微“两增两控”统计、1104/EAST5/金数/总账跨报表硬勾稽矩阵。
- **列车 2 · 企业级 ETL 工程化与血缘治理（v38–v42）**：字段级 SQL 血缘静态解析器、脏数据扫描与可回滚清洗 SQL 补丁生成、夜间 T+1 批处理 DAG 关键路径（CPM）与 SLA 分析、源库表结构版本漂移（Schema Drift）检测、JR/T 0197 脱敏算法明文/密文实时对比工作台。
- **列车 3 · 监管现场实施协同与验收闭环（v43–v47）**：UAT 用户验收测试用例矩阵与签收通过率追踪、需求变更请求（CR）人天与风险评估审批流、商业银行一线实施避坑知识库全文检索、DEV/SIT/UAT/PROD 多环境配置漂移标红、一键导出《客户 UAT 验收签字单与项目结项报告.docx》。
- **列车 4 · 智能巡检、性能压测与工程收口（v48–v52）**：10 项全链路自动化智能巡检机器人、10 万/100 万/500 万级借据跑批压测模拟、全生命周期统一审计活动时间轴、桌面端「专题监管与工程治理中心」及 `Cmd+K` 扩展，配合 85+ OpenAPI 接口契约与 21/21 Pytest 全绿门禁。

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
