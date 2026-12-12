# 监管报送项目实施工作台（RegPilot）SDD 系统规格说明书

- **文档版本**：v1.0
- **创建日期**：2026-12-13
- **开发范式**：SDD（Spec-Driven Development，规范驱动开发）
- **目标产物**：深度 SDD 架构蓝图 + 可运行的双端高保真交互原型（服务端安全沙箱 + 客户端桌面办公智能体）

---

## 1. 背景与系统目标

### 1.1 业务预设背景
本系统面向金融机构（以商业银行为典型场景）**监管报送软件项目的驻场实施团队**。假设实施公司已具备成熟的自研监管报送产品体系，典型架构为三层：
1. **源系统贴源层（ODS）**：核心账务系统、信贷管理系统（CMS）、总账系统（GL）等贴源数据。
2. **统一监管数据集市层（RDM）**：公司报送产品内置的标准化监管数据模型（如 `rdm_loan_detail`、`rdm_cust_info`）。
3. **监管报送与检核层（RPT）**：覆盖三大典型银行业监管制度：
   - **1104 非现场监管报表**（如 `G01 资产负债项目统计表`）
   - **EAST 5.0 监管数据标准化明细**（如 `XDHT 信贷合同`、`XDJJ 贷款借据`）
   - **人行金融基础数据**（如 `DKMX 贷款明细`）

实施团队在项目现场的核心工作为：**监管政策解读 → 元数据差距分析 → IT-Mapping 与 ETL 数据开发造数 → 监管数据质量测试 → 报表初始化与历史/明细比对 → 问题血缘归因 → 合规与跨制度勾稽校验 → 交付文档与项目周报编写 → 报送应用一键部署及 SSH 远程服务器发布**。

### 1.2 系统目标与核心设计原则
1. **双端安全隔离（Dual-Plane Isolation）**：
   - **客户端桌面办公智能体（Control & Office Plane）**：承载办公文档接入、可视化专业工作视图、常驻 Office Copilot 对话及人工审批签批（HITL），**不直接持有敏感全量生产明细数据与目标主机直连权限**。
   - **服务端安全沙箱（Execution & Data Sandbox Plane）**：承载 13 个 Agent 的编排运行时、三层数仓内存沙箱、ETL/造数执行器、比对归因与跨制度引擎、以及 SSH 远程部署沙箱执行器。所有高危动作均落审计账本（Audit Ledger）。
2. **规范驱动（Spec as Single Source of Truth）**：
   - 所有 13 个 AI Agent 的角色提示词（Prompt）、输入输出契约（Schema）、绑定工具（Tools）与人工门禁（HITL Gate）统一声明在 `specs/agents/*.yaml`；
   - 领域元数据字典与跨制度勾稽规则声明在 `specs/domain/*.yaml`；
   - 服务端运行时直接加载上述 YAML 契约执行，客户端内置“SDD 规范浏览器”实时透明检视。
3. **双模推理驱动（Dual-Mode Reasoning）**：
   - **默认内置高保真领域推演模式**：零外部 API Key 即可开箱即用，通过真实调用后端 DuckDB/SQLite 沙箱计算引擎，以 SSE 流式返回完整的 ReAct（`Thought → Tool Call → Sandbox Observation → Conclusion`）执行轨迹；
   - **可选真实 LLM 接入模式**：支持在桌面端配置任意 OpenAI 兼容接口（OpenAI / DeepSeek / 通义千问 / 私有化 vLLM），由真实大模型读取同一套 `specs/agents/*.yaml` 驱动工具调用。

---

## 2. 总体架构与双端通信规范

### 2.1 系统拓扑架构

```mermaid
flowchart LR
    subgraph Client["客户端桌面办公智能体 (React + TS + Vite / Electron 壳)"]
        TopBar["顶部项目上下文与沙箱监控栏"]
        Nav["左侧四阶段生命周期导航 (13项能力)"]
        Views["中间专业多模态工作区"]
        Copilot["右侧 Office Copilot 与 HITL 审批队列"]
    end

    subgraph Protocol["受控通信总线 (HTTP REST + SSE Event Stream)"]
        REST["业务资产与沙箱查询 REST API"]
        SSE["Agent ReAct 思考流与 SSH 终端日志 SSE"]
        HITL["高危指令一次性审批令牌 (HITL Token)"]
    end

    subgraph Server["服务端安全沙箱 (Python FastAPI)"]
        SpecLoader["SDD Spec 加载器 (specs/**/*.yaml)"]
        Orchestrator["Master Orchestrator (13-Agent 编排器)"]
        Reasoner["双模推理层 (Deterministic Domain / OpenAI-Compatible)"]
        subgraph Sandbox["四大隔离沙箱引擎"]
            DW["1. DuckDB 三层数仓沙箱 (ODS/RDM/RPT)"]
            ETL["2. ETL 生成与合成造数沙箱"]
            Recon["3. 比对归因与跨制度校验引擎"]
            SSH["4. SSH 远程部署沙箱 (虚拟集群 + Paramiko适配器)"]
        end
        Ledger["不可篡改操作审计账本 (SQLite)"]
    end

    Client <--> Protocol
    Protocol <--> Server
    SpecLoader --> Orchestrator
    Orchestrator --> Reasoner
    Orchestrator --> Sandbox
    Sandbox --> Ledger
```

### 2.2 强制 HITL（Human-in-the-Loop）人工门禁规范
以下三类涉及数据变更、合规例外或服务器运维的操作在架构层强制拦截：
1. `etl_write_sandbox`：将生成的 ETL SQL 在沙箱 `RDM/RPT` 层建表或写入数据。
2. `compliance_waiver`：对高风险监管合规告警签署人工核查与例外放行。
3. `deploy_execute`：执行智能一键应用部署或 AI SSH 远程服务器部署/回滚。

**门禁交互协议**：
1. Agent 判定需要执行高危工具时，服务端创建 `HitlApprovalRequest`（状态 `PENDING`，含 `action_type`、`risk_level`、`preview_payload`、`impact_scope`），通过 SSE 推送至客户端右侧审批队列并挂起执行。
2. 顾问在客户端审查脚本/影响范围，点击“批准执行”或“驳回”。
3. 批准后客户端调用 `POST /api/hitl/{approval_id}/decision`，服务端核验并签发一次性执行令牌，恢复沙箱工具执行并将操作人、时间戳、审批内容写入 `AuditLedger`。

---

## 3. 共享项目上下文与预置仿真数据规范

### 3.1 共享项目上下文模型（Project Context Graph）
系统以单个项目（默认预置：`PRJ-2026-Q4 某城商行 1104/EAST5/金数 统一报送升级项目`）为核心聚合根，贯穿 13 个 Agent 的共享上下文：

| 实体 | 核心字段 | 上下游联动关系 |
| :--- | :--- | :--- |
| `RegulatoryPolicy` | `id`, `regime` (`1104`/`EAST5`/`PBOC_FIN`), `doc_no`, `title`, `effective_date`, `clauses[]` | 解读产出变更条款，驱动元数据缺口分析 |
| `MetadataTable` / `Column` | `layer` (`ODS`/`RDM`/`RPT`), `table_name`, `cn_name`, `columns[]`, `upstream_refs[]` | 为业务分析、Mapping 生成与问题逆向归因提供血缘图谱 |
| `ItMapping` | `id`, `target_table`, `target_col`, `source_table`, `source_col`, `transform_expr`, `code_map`, `status` | 驱动 ETL 脚本生成、造数验证与归因穿透 |
| `EtlArtifact` | `id`, `mapping_id`, `sql_code`, `synth_cases[]`, `last_run_status`, `rows_affected` | 产出可执行脚本与沙箱试跑证据 |
| `QualityTestRun` | `id`, `target_table`, `rules_total`, `rules_passed`, `failures[]` | 监管数据测试结果，直接流向归因 Agent |
| `ReconciliationReport` | `id`, `kind` (`INIT_VS_HIST`/`DETAIL_DIFF`), `metrics[]`, `diff_rows[]` | 支撑历史期波动分析与明细主键级对账 |
| `AttributionIssue` | `id`, `source_ref`, `root_cause_layer`, `root_cause_desc`, `fix_sql`, `status` | 汇总进入交付测试报告与项目周报 |
| `ComplianceFinding` | `id`, `rule_code`, `severity`, `precedent_ref`, `affected_records`, `remediation` | 监管合规分析结果 |
| `CrossRegimeCheck` | `id`, `check_name`, `left_regime`, `right_regime`, `left_val`, `right_val`, `delta`, `tolerance`, `status`, `explanation` | 跨制度总分/表间勾稽校验矩阵 |
| `DeliveryArtifact` | `id`, `doc_type` (`BRD`/`MAPPING`/`TEST_REPORT`/`WEEKLY`), `title`, `markdown_content`, `created_at` | 自动汇总上下文生成的交付物与周报 |
| `DeploymentTask` | `id`, `mode` (`ONECLICK`/`SSH_REMOTE`), `target_host`, `package_version`, `steps[]`, `logs[]`, `status` | 记录部署与回滚全过程，写入周报与审计账本 |

### 3.2 三层数仓沙箱预置真实缺陷场景（用于端到端真实计算验证）
服务端启动时在内存 DuckDB 沙箱中自动构建以下三层表与仿真银行数据，并精准埋设 **5 类典型实施现场问题**：
1. **源贴源层（ODS）**：`ods_core_loan_acct`（核心贷款借据账务，20 笔企业/个人贷款）、`ods_cms_contract`（信贷合同表）、`ods_gl_balance`（总账科目余额表）。
2. **统一集市层（RDM）**：`rdm_loan_detail`、`rdm_cust_info`。
3. **监管报送层（RPT）**：`rpt_1104_g01`（本期初始化）、`rpt_1104_g01_hist`（上期历史报送）、`rpt_east5_xdjj`（EAST 5.0 贷款借据明细）、`rpt_pboc_dkmx`（人行金数贷款明细）及 `rpt_east5_xdjj_legacy`（旧系统对照底表）。
4. **预置 5 类真实业务缺陷**（所有测试、比对、归因、合规、跨制度校验均由真实 SQL 在 DuckDB 跑出）：
   - **缺陷 A（码值映射缺失）**：2 笔绿色小微企业贷款在 IT-Mapping 行业码映射中未覆盖新国标码值 `C3985`，导致 `rpt_east5_xdjj.industry_code` 落空值（触发监管数据质量测试失败）。
   - **缺陷 B（历史初始化异动）**：`rpt_1104_g01` 中“普惠小微企业贷款余额”本期初始化值较上期历史报送激增 `+14.8%`（超 `±5%` 阈值），系新增 1 笔口径归类错误的城投关联企业贷款所致。
   - **缺陷 C（明细对账差异）**：新集市生成的 `rpt_east5_xdjj` 与旧报送底表 `rpt_east5_xdjj_legacy` 比对，发现 1 笔借据 `LN20260009` 欠息金额相差 `¥42,500.00`（原因为 Mapping 遗漏表外欠息字段累加）及 1 笔仅存在于新表的核销借据。
   - **缺陷 D（监管合规高风险）**：借据 `LN20260014` 逾期天数已达 `112 天`（> 90 天），但五级分类仍上报为“关注类”而非“次级/不良类”，违反《商业银行金融资产风险分类办法》，触发高危合规预警与监管处罚案例匹配。
   - **缺陷 E（跨制度勾稽差异）**：`1104 G01 各项贷款总额` 与 `EAST 5.0 贷款借据余额合计` 存在 `¥12,000,000.00` 差额，`人行金数贷款余额` 与 `EAST 5.0` 一致；经跨制度引擎自动分析，系 1 笔 `1,200 万元` 委托贷款在 1104 G01 中不计入表内各项贷款，而 EAST 5.0 `XDJJ` 需含表外/委托信贷台账所致（给出合理解释 vs 异常差异区分）。

---

## 4. 13 个专项 AI Agent SDD 契约规范

每个 Agent 在 `specs/agents/` 目录下拥有独立 YAML 契约文件，统一结构如下：

```yaml
id: "01_policy_interpreter"
name: "监管发文解读 Agent"
group: "analysis"            # analysis | engineering | reconciliation | delivery_ops
version: "1.0.0"
hitl_required: false
description: "..."
system_prompt: "..."
input_schema: { ... }
output_schema: { ... }
bound_tools: ["parse_policy_clauses", "diff_regime_version"]
```

13 个 Agent 完整清单：
1. `01_policy_interpreter`（监管发文解读 Agent）：解析红头文件原文，提取文号、生效日期、新增/变更/废止条款及受影响 1104/EAST5/金数报表清单。
2. `02_metadata_analyst`（元数据业务分析 Agent）：结合三层元数据字典 `ODS → RDM → RPT` 识别字段缺口、口径冲突与完整表/字段血缘链路。
3. `03_etl_synth_engineer`（IT-Mapping ETL 开发与造数验证 Agent）：读取 IT-Mapping 规则生成可执行 DuckDB/Spark SQL，自动合成边界测试样本（正常、空值、枚举越界、超额边界）并在沙箱试跑验证（写表前触发 HITL 门禁）。
4. `04_reg_data_tester`（监管数据测试 Agent）：执行非空性、主键唯一性、枚举码值域、表内加总、逻辑关系五大类监管检核规则并输出失败样本明细。
5. `05_report_init_comparator`（报表初始化与历史数据比对 Agent）：对比本期初始化报表与历史期报送快照，计算绝对差额、环比波动率并标记超阈值异动项。
6. `06_detail_reconciler`（明细数据比对分析 Agent）：执行主键级 Full Outer Join 明细对账，输出仅左表、仅右表、字段不一致明细及差异维度分布。
7. `07_issue_attribution`（数据问题归因分析 Agent）：针对任意测试失败项或比对差异主键，自动沿 `RPT → RDM → IT-Mapping → ODS` 四层血缘逆向采样取证，定位根因层级并生成修复 SQL 补丁。
8. `08_compliance_analyzer`（监管数据合规分析 Agent）：围绕五级分类偏离、大额风险暴露、关联交易、涉农/普惠口径错划等监管重点进行合规扫描，匹配典型处罚案例并支持 HITL 例外放行审签。
9. `09_cross_regime_validator`（跨监管制度校验 Agent）：自动执行 `1104 ↔ EAST 5.0 ↔ 人行金数` 跨制度总分与表间勾稽核对，区分“制度口径天然差异”与“加工错误导致真差异”。
10. `10_delivery_doc_writer`（项目交付文档生成 Agent）：动态汇总项目上下文图谱，一键生成可编辑、可导出的《监管需求分析说明书》《IT-Mapping 映射设计规范》《UAT 数据测试与合规比对报告》。
11. `11_weekly_report_writer`（项目周报生成 Agent）：自动聚合本周 ETL 完成率、数据测试通过率、缺陷归因关闭进度、跨制度核对状态与部署记录，输出标准实施周报。
12. `12_oneclick_deployer`（智能一键应用部署 Agent）：针对公司现有报送产品（RDM 增量脚本 + 报表引擎 WAR/JAR 包 + 检核规则包），编排环境预检 → 自动备份 → SQL 迁移 → 服务发布 → 冒烟校验流水线（触发 HITL 门禁）。
13. `13_ssh_remote_deployer`（AI SSH 远程部署 Agent）：支持虚拟金融内网主机沙箱（默认开箱即用）与真实 Linux SSH 主机（Paramiko 适配器）双模式；经 HITL 高危签批后，实时流式输出 SSH 握手、磁盘/内存/端口预检、SCP 分发、增量迁移、`systemctl` 滚动重启、日志异常诊断及一键回滚。

---

## 5. 后端 API 契约与前端桌面工作台规范

### 5.1 核心 REST & SSE 接口契约
| 方法 & 路径 | 职责 |
| :--- | :--- |
| `GET /api/health` | 返回沙箱连通状态、DuckDB 表统计、已加载 Agent 契约数、当前推理模式 |
| `GET /api/specs` | 返回所有 13 个 Agent YAML 契约与领域规范（供客户端 SDD 规范浏览器展示） |
| `GET /api/project/overview` | 返回项目总览驾驶舱 KPI、四阶段完成度、风险告警与审计摘要 |
| `GET /api/workspace/policies` | 获取监管发文与条款列表 |
| `GET /api/workspace/metadata` | 获取 `ODS/RDM/RPT` 元数据目录与血缘边 |
| `GET /api/workspace/mappings` & `PUT /api/workspace/mappings/{id}` | 获取与在线编辑 IT-Mapping 规范 |
| `POST /api/agents/{agent_id}/run` (SSE) | 流式触发指定 Agent 执行（推送 `thought`, `tool_call`, `observation`, `hitl_required`, `result`, `done` 事件） |
| `GET /api/hitl/pending` & `POST /api/hitl/{id}/decision` | 查询待签批高危操作并提交批准/驳回决议 |
| `GET /api/sandbox/reconcile/init-hist` | 实时运行 DuckDB 初始化 vs 历史报送比对 |
| `GET /api/sandbox/reconcile/detail` | 实时运行 DuckDB 明细主键对账 |
| `GET /api/sandbox/quality-tests` | 实时运行 DuckDB 监管数据质量测试 |
| `GET /api/sandbox/compliance` | 实时运行监管合规规则扫描 |
| `GET /api/sandbox/cross-regime` | 实时运行 1104/EAST5/金数 跨制度校验 |
| `GET /api/deploy/hosts` & `POST /api/deploy/ssh/execute` (SSE) | 获取目标主机拓扑并流式执行一键/SSH 远程部署或回滚 |
| `GET /api/audit/logs` | 查询不可篡改沙箱操作审计日志 |
| `POST /api/settings/llm` | 动态切换内置高保真领域推演 / 真实 OpenAI 兼容 LLM 配置 |

### 5.2 客户端桌面办公智能体界面规范
- **桌面载体**：React 19 + TypeScript + Vite + Tailwind CSS，附带标准 `electron/main.cjs` 桌面壳入口，既支持浏览器直接访问（`http://localhost:5173`），也支持通过 Electron 以原生 macOS/Windows 桌面应用窗口启动。
- **视觉美学**：精准克制的金融工程工作台风格（清爽灰白办公主画布 + 高对比深色 SQL/SSH 终端面板 + 语义化状态色：合规绿、预警琥珀、阻断红、沙箱隔离靛蓝），避免花哨渐变与低信息密度卡片堆砌。
- **四区联动布局**：顶部项目与沙箱监控栏 + 左侧四阶段 13 模块导航树 + 中间多模态专业工作区 + 右侧常驻 Office Agent Copilot 与 HITL 审批队列（可折叠）。

---

## 6. 错误处理与验证策略

1. **契约一致性校验（SDD Guardrail）**：后端单元测试自动校验 `specs/agents/*.yaml` 完整覆盖全部 13 个 Agent ID、必填字段合法且绑定的每个 Tool 在沙箱注册表中真实存在。
2. **沙箱容错与隔离**：DuckDB 执行用户自定义或生成 SQL 时启用只读/受控沙箱事务保护；异常 SQL 捕获语法与执行错误并结构化回传给 Agent 进行自我诊断提示。
3. **部署回滚保障**：SSH 远程部署任一步骤（预检/迁移/健康检查）失败时，状态机自动提供并支持触发 `ssh_rollback` 回滚至上一个已备份版本，保证演示与生产语义一致。
4. **端到端验证**：
   - 后端 `pytest` 覆盖：13 个 Agent Spec 加载测试、DuckDB 三层数仓预置缺陷精准检出测试、ETL 生成与造数验证测试、HITL 门禁审批流测试、SSH 虚拟部署与回滚流测试；
   - 前端 TypeScript 类型检查 + `vite build` 生产构建验证；
   - 实际拉起双端服务并验证核心 API 与页面可访问无报错。
