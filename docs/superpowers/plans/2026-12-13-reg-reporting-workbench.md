# 监管报送项目实施工作台（RegPilot）SDD 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建符合 SDD（规范驱动开发）范式的“监管报送项目实施工作台（RegPilot）”，包含可运行的 Python FastAPI 服务端安全沙箱与 React/TypeScript（兼容 Electron 桌面壳）客户端桌面办公智能体，完整覆盖 13 项金融监管报送 AI Agent 实施能力。

**Architecture:** 采用双端安全隔离架构：客户端（Control & Office Plane）负责本地办公交互、专业多模态视图、常驻 Office Copilot 与强制 HITL 人工签批；服务端（Execution & Data Sandbox Plane）运行时直接加载 `specs/` 目录下的 13 份 Agent YAML 契约与领域规范，驱动 DuckDB 三层数仓沙箱（ODS/RDM/RPT）、ETL 造数引擎、比对归因与跨制度引擎、以及虚拟/Paramiko 双模 SSH 部署引擎，所有敏感操作落 SQLite 审计账本。

**Tech Stack:** Python 3.9+, FastAPI, Uvicorn, DuckDB, PyYAML, Pydantic v2, Pytest, React 19, TypeScript, Vite, Tailwind CSS, Lucide React, Electron shell.

## Global Constraints

- 所有代码与规范文件位于 `/Users/srr/.gemini/antigravity/scratch/reg-reporting-workbench`。
- Python 环境兼容 macOS 自带 `python3`（3.9.6），使用 `from __future__ import annotations` 并创建独立 `.venv`；Node 环境位于 `/Users/srr/.nvm/versions/node/v26.7.0/bin`。
- 13 个 Agent 契约必须以 YAML 存放在 `specs/agents/` 并由服务端运行时直接加载，禁止写死脱离 Spec 的列表。
- 三层数仓沙箱预置 1104 + EAST 5.0 + 人行金融基础数据样本及 5 类真实金融监管缺陷，所有测试/比对/归因/合规/跨制度结果由 DuckDB 真实 SQL 计算产出。
- 涉及 `etl_write_sandbox`、`compliance_waiver`、`deploy_execute` 三类动作必须走 HITL 审批状态机并记录审计账本。
- 界面全部使用中文，专业金融工程工作台风格。

---

## File Structure

```text
reg-reporting-workbench/
├── specs/
│   ├── domain/
│   │   ├── metadata_schema.yaml          # ODS/RDM/RPT 三层元数据与血缘规范
│   │   └── cross_regime_rules.yaml       # 1104/EAST5/金数 跨制度校验规则
│   └── agents/                           # 13 个 Agent 独立 SDD 契约
│       ├── 01_policy_interpreter.yaml ... 13_ssh_remote_deployer.yaml
├── server-sandbox/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                       # FastAPI 入口、CORS、生命周期初始化
│   │   ├── core/
│   │   │   ├── spec_loader.py            # 加载校验 specs/ YAML 契约
│   │   │   ├── audit.py                  # SQLite 不可篡改审计账本
│   │   │   ├── hitl.py                   # HITL 审批状态机与一次性令牌
│   │   │   └── llm_engine.py             # 双模推理引擎 (内置领域引擎 + OpenAI兼容API)
│   │   ├── sandbox/
│   │   │   ├── warehouse.py              # DuckDB 三层数仓初始化与预置 5 类缺陷
│   │   │   ├── etl_synth.py              # IT-Mapping -> SQL 生成与合成造数验证
│   │   │   ├── reconcile.py              # 数据质量测试/历史比对/明细对账/血缘归因/合规/跨制度
│   │   │   └── ssh_deploy.py             # 一键部署 & 虚拟/Paramiko SSH 远程部署与回滚
│   │   ├── agents/
│   │   │   └── orchestrator.py           # 13-Agent 主控编排器、工具绑定、文档与周报汇编
│   │   └── api/
│   │       └── routes.py                 # REST & SSE 接口定义
│   └── tests/
│       ├── test_specs.py
│       ├── test_sandbox_engines.py
│       ├── test_hitl_and_deploy.py
│       └── test_api_e2e.py
├── desktop-client/
│   ├── package.json / vite.config.ts / tsconfig.json / index.html
│   ├── electron/main.cjs                 # Electron 桌面应用壳入口
│   └── src/
│       ├── main.tsx / App.tsx / index.css
│       ├── api/client.ts                 # 强类型 API 客户端与 SSE 消费器
│       ├── types/index.ts                # 领域与 Agent 类型定义
│       ├── components/
│       │   ├── TopBar.tsx                # 顶部项目栏/沙箱监控/LLM设置/SDD规范入口
│       │   ├── SidebarNav.tsx            # 左侧四阶段 13 模块导航树
│       │   ├── CopilotPanel.tsx          # 右侧常驻 Office Copilot ReAct 流与 HITL 审批台
│       │   ├── SpecBrowserModal.tsx      # SDD YAML 规范透明浏览器
│       │   └── LlmSettingsModal.tsx      # 双模推理引擎配置弹窗
│       └── views/
│           ├── OverviewView.tsx          # 项目驾驶舱与审计摘要
│           ├── PolicyView.tsx            # 01 监管发文解读
│           ├── MetadataView.tsx          # 02 元数据业务分析与三层血缘
│           ├── EtlMappingView.tsx        # 03 IT-Mapping 与 ETL 造数沙箱
│           ├── QualityTestView.tsx       # 04 监管数据测试
│           ├── InitHistCompareView.tsx   # 05 报表初始化与历史数据比对
│           ├── DetailReconcileView.tsx   # 06 明细数据比对分析
│           ├── AttributionView.tsx       # 07 数据问题四层血缘归因分析
│           ├── ComplianceView.tsx        # 08 监管数据合规分析
│           ├── CrossRegimeView.tsx       # 09 跨监管制度校验
│           ├── DeliveryDocsView.tsx      # 10 项目交付文档生成
│           ├── WeeklyReportView.tsx      # 11 项目周报生成
│           └── DeployOpsView.tsx         # 12 智能一键部署 & 13 AI SSH 远程部署终端
└── scripts/
    └── dev.sh                            # 一键并行启动服务端沙箱与客户端桌面工作台
```

---

### Task 1: SDD 领域规范与 13 个 Agent 契约体系

**Files:**
- Create: `specs/domain/metadata_schema.yaml`
- Create: `specs/domain/cross_regime_rules.yaml`
- Create: `specs/agents/01_policy_interpreter.yaml` through `specs/agents/13_ssh_remote_deployer.yaml`
- Create: `server-sandbox/requirements.txt`
- Create: `server-sandbox/app/__init__.py`, `server-sandbox/app/core/__init__.py`, `server-sandbox/app/core/spec_loader.py`
- Test: `server-sandbox/tests/test_specs.py`

**Interfaces:**
- Produces: `SpecRegistry.load(specs_dir: Path) -> SpecRegistry`, `registry.get_agent(agent_id: str) -> AgentSpec`, `registry.list_agents() -> list[AgentSpec]`, `registry.metadata_schema: dict`, `registry.cross_regime_rules: list[dict]`

- [ ] **Step 1: 创建 Python 虚拟环境并安装服务端依赖**
  编写 `server-sandbox/requirements.txt`（包含 `fastapi`, `uvicorn[standard]`, `duckdb`, `pyyaml`, `pydantic`, `httpx`, `pytest`, `paramiko`），执行：
  ```bash
  cd /Users/srr/.gemini/antigravity/scratch/reg-reporting-workbench/server-sandbox
  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
  ```

- [ ] **Step 2: 编写 2 份领域规范与全部 13 份 Agent YAML 契约**
  在 `specs/domain/` 中定义 ODS/RDM/RPT 三层表字段血缘与 1104/EAST5/金数 跨制度规则；在 `specs/agents/` 中完整编写 13 份 Agent 契约（含中文角色 `system_prompt`、`input_schema`、`output_schema`、`bound_tools`、`hitl_required`、`hitl_action_type`）。

- [ ] **Step 3: 编写失败测试 `tests/test_specs.py` 并运行验证失败**
  测试断言：加载 `specs/` 后恰好包含 13 个 Agent、关键 ID 齐全、高危 Agent（`03_etl_synth_engineer`, `08_compliance_analyzer`, `12_oneclick_deployer`, `13_ssh_remote_deployer`）均标记 `hitl_required: true`，且领域元数据包含 `ODS`/`RDM`/`RPT` 三层。
  Run: `.venv/bin/pytest tests/test_specs.py -v`

- [ ] **Step 4: 实现 `app/core/spec_loader.py` 并通过测试**
  使用 Pydantic 模型严格校验每个 Agent YAML 与领域 YAML，运行 `.venv/bin/pytest tests/test_specs.py -v` 确认全绿。

- [ ] **Step 5: 提交 Task 1**
  `git add specs server-sandbox/requirements.txt server-sandbox/app server-sandbox/tests/test_specs.py && git commit -m "feat: add SDD domain & 13 agent YAML specs with validated SpecRegistry"`

---

### Task 2: DuckDB 三层数仓沙箱与五大核心数据计算引擎

**Files:**
- Create: `server-sandbox/app/sandbox/__init__.py`
- Create: `server-sandbox/app/sandbox/warehouse.py`
- Create: `server-sandbox/app/sandbox/etl_synth.py`
- Create: `server-sandbox/app/sandbox/reconcile.py`
- Test: `server-sandbox/tests/test_sandbox_engines.py`

**Interfaces:**
- Produces:
  - `SandboxWarehouse`：`get_overview_stats()`, `list_policies()`, `get_metadata_graph()`, `list_mappings()`, `update_mapping(mapping_id, payload)`, `query(sql)`
  - `EtlSynthEngine(warehouse)`：`generate_etl_sql(mapping_id)`, `synthesize_test_data(mapping_id)`, `execute_sandbox_etl(sql, dry_run=False)`
  - `ReconciliationEngine(warehouse)`：`run_quality_tests()`, `compare_init_vs_history()`, `reconcile_detail_tables()`, `attribute_issue(issue_key)`, `run_compliance_audit()`, `run_cross_regime_checks()`

- [ ] **Step 1: 编写 `tests/test_sandbox_engines.py` 失败测试**
  精准断言 5 类预置金融监管缺陷全部由 DuckDB 真实 SQL 检出：
  - 质量测试检出 2 笔 `industry_code` 为空记录；
  - 历史初始化比对检出“普惠小微企业贷款余额”增幅 `> 10%` 异动；
  - 明细对账检出 `LN20260009` 欠息相差 `42500.0` 及 1 笔仅新表记录；
  - 合规分析检出 `LN20260014` 逾期 `112` 天仍分类“关注”高危风险；
  - 跨制度校验检出 `1104 G01` 与 `EAST 5.0` 差额 `12000000.0` 并识别委托贷款口径原因；
  - 归因穿透返回 `RPT -> RDM -> IT-Mapping -> ODS` 完整四层证据链与修复 SQL；
  - ETL 引擎成功生成 SQL 并执行边界造数验证。

- [ ] **Step 2: 实现 `warehouse.py`、`etl_synth.py`、`reconcile.py`**
  在 DuckDB 中真实建表并灌入 20 笔完整企业/个人/绿色/小微/委托贷款数据及三层快照，实现全部真实 SQL 检核、比对、归因与合成造数逻辑。

- [ ] **Step 3: 运行 `pytest tests/test_sandbox_engines.py -v` 验证全绿并提交**
  `git add server-sandbox/app/sandbox server-sandbox/tests/test_sandbox_engines.py && git commit -m "feat: implement DuckDB 3-layer warehouse sandbox and reconciliation/ETL engines"`

---

### Task 3: HITL 安全门禁、SQLite 审计账本与 SSH 远程部署沙箱

**Files:**
- Create: `server-sandbox/app/core/audit.py`
- Create: `server-sandbox/app/core/hitl.py`
- Create: `server-sandbox/app/sandbox/ssh_deploy.py`
- Test: `server-sandbox/tests/test_hitl_and_deploy.py`

**Interfaces:**
- Produces:
  - `AuditLedger(db_path)`：`record(actor, action, target, status, detail)`, `list_logs(limit=50)`
  - `HitlGateManager(audit)`：`create_request(agent_id, action_type, risk_level, title, preview_payload, impact_scope)`, `decide(req_id, approved, reviewer, comment)`, `consume_token(token)`, `list_requests()`
  - `SshDeployEngine(audit)`：`list_hosts()`, `stream_deploy(mode, host_id, package_version, ssh_override=None)`, `stream_rollback(host_id, target_version)`

- [ ] **Step 1: 编写 `tests/test_hitl_and_deploy.py` 失败测试**
  验证：未批准请求不可消费令牌；批准后签发一次性令牌且消费一次后失效；审计账本持久化记录审批与部署流水；虚拟 SSH 集群流式部署产出预检/备份/RDM迁移/服务重启/健康检查事件并支持回滚。

- [ ] **Step 2: 实现 `audit.py`、`hitl.py`、`ssh_deploy.py`**
  `ssh_deploy.py` 默认走内置三主机金融内网仿真集群（`UAT-RDM-DB-01`, `UAT-REG-APP-01`, `PROD-REG-APP-02`），同时提供真实 `paramiko` 执行分支当 `ssh_override` 提供真实主机凭据时直连执行。

- [ ] **Step 3: 运行 `pytest tests/test_hitl_and_deploy.py -v` 验证全绿并提交**

---

### Task 4: 13-Agent 主控编排器、双模推理引擎与 FastAPI 服务层

**Files:**
- Create: `server-sandbox/app/core/llm_engine.py`
- Create: `server-sandbox/app/agents/__init__.py`
- Create: `server-sandbox/app/agents/orchestrator.py`
- Create: `server-sandbox/app/api/__init__.py`
- Create: `server-sandbox/app/api/routes.py`
- Create: `server-sandbox/app/main.py`
- Test: `server-sandbox/tests/test_api_e2e.py`

**Interfaces:**
- Produces: FastAPI `app` 暴露所有规格说明书第 5.1 节定义的 REST & SSE 端点。

- [ ] **Step 1: 实现 `llm_engine.py` 与 `orchestrator.py`**
  - 统一驱动全部 13 个 Agent，执行 `Thought → Tool Call → Sandbox Observation → HITL Gate (if needed) → Structured Result` SSE 流；
  - `10_delivery_doc_writer` 与 `11_weekly_report_writer` 实时汇总 DuckDB 测试/比对/合规/部署上下文生成结构化 Markdown 文档与周报；
  - 支持动态切换真实 OpenAI 兼容 LLM 推理增强总结。

- [ ] **Step 2: 实现 `routes.py` 与 `main.py` 并编写 `tests/test_api_e2e.py`**
  使用 `fastapi.testclient.TestClient` 覆盖健康检查、Spec 列表、驾驶舱总览、所有沙箱计算端点、Agent SSE 执行、HITL 审批流与部署流。

- [ ] **Step 3: 运行全套服务端测试 `.venv/bin/pytest -v` 验证全部通过并提交**

---

### Task 5: 客户端桌面办公智能体脚手架与四区工作台壳层

**Files:**
- Create: `desktop-client/package.json`, `vite.config.ts`, `tsconfig.json`, `index.html`, `electron/main.cjs`
- Create: `desktop-client/src/main.tsx`, `src/index.css`, `src/types/index.ts`, `src/api/client.ts`
- Create: `desktop-client/src/components/TopBar.tsx`, `SidebarNav.tsx`, `CopilotPanel.tsx`, `SpecBrowserModal.tsx`, `LlmSettingsModal.tsx`
- Create: `desktop-client/src/App.tsx`

- [ ] **Step 1: 初始化前端工程并安装依赖**
  使用 NVM Node (`v26.7.0`) 安装 `react`, `react-dom`, `lucide-react`, `tailwindcss`, `@tailwindcss/vite`, `typescript`, `vite`, `@vitejs/plugin-react`。配置 Electron 桌面壳 `electron/main.cjs` 及启动脚本。

- [ ] **Step 2: 实现强类型 API/SSE 客户端与桌面四区壳层**
  包含顶部沙箱监控栏、左侧四阶段 13 模块导航、右侧常驻 Office Copilot（实时流式展示 ReAct 思考步骤 + 一键调用任意 Agent + HITL 高危操作审批队列）以及 SDD YAML 规范透明浏览器和 LLM 双模设置弹窗。

- [ ] **Step 3: 运行 `npm run build` 验证类型与打包通过并提交**

---

### Task 6: 核心业务视图（驾驶舱 + 前 9 个监管实施工作区模块）

**Files:**
- Create: `desktop-client/src/views/OverviewView.tsx`
- Create: `desktop-client/src/views/PolicyView.tsx`
- Create: `desktop-client/src/views/MetadataView.tsx`
- Create: `desktop-client/src/views/EtlMappingView.tsx`
- Create: `desktop-client/src/views/QualityTestView.tsx`
- Create: `desktop-client/src/views/InitHistCompareView.tsx`
- Create: `desktop-client/src/views/DetailReconcileView.tsx`
- Create: `desktop-client/src/views/AttributionView.tsx`
- Create: `desktop-client/src/views/ComplianceView.tsx`
- Create: `desktop-client/src/views/CrossRegimeView.tsx`
- Modify: `desktop-client/src/App.tsx`

- [ ] **Step 1: 实现阶段 01 视图（驾驶舱、监管发文双栏解读、三层元数据与交互式血缘图谱）**
- [ ] **Step 2: 实现阶段 02 视图（可编辑 IT-Mapping + ETL SQL 生成与造数验证沙箱、监管数据质量测试）**
- [ ] **Step 3: 实现阶段 03 视图（初始化 vs 历史报表异动比对、明细主键对账分析、四层血缘逆向归因穿透、监管合规与处罚案例分析、1104/EAST5/金数跨制度勾稽矩阵）**
- [ ] **Step 4: 每个模块均打通“调用对应 AI Agent 深度分析”按钮，联动右侧 Copilot 实时 ReAct 流与 HITL 审批，运行 `npm run build` 验证无报错并提交**

---

### Task 7: 交付文档、项目周报、一键与 AI SSH 远程部署终端及端到端验证

**Files:**
- Create: `desktop-client/src/views/DeliveryDocsView.tsx`
- Create: `desktop-client/src/views/WeeklyReportView.tsx`
- Create: `desktop-client/src/views/DeployOpsView.tsx`
- Create: `scripts/dev.sh`
- Create: `README.md`
- Modify: `desktop-client/src/App.tsx`

- [ ] **Step 1: 实现 `DeliveryDocsView.tsx` 与 `WeeklyReportView.tsx`**
  支持实时调用 Agent 汇总项目上下文生成《业务需求分析说明书》《IT-Mapping 设计规范》《UAT 数据测试与合规报告》及项目周报，支持 Markdown 预览与一键本地下载导出。

- [ ] **Step 2: 实现 `DeployOpsView.tsx`**
  融合 **12 智能一键应用部署** 与 **13 AI SSH 远程部署**：支持选择目标环境/主机（内置虚拟集群沙箱或切换真实 SSH 主机凭据），触发 HITL 高危审批门禁，审批通过后实时流式渲染深色仿真 SSH 终端输出、部署阶段进度条、AI 日志诊断与一键回滚按钮。

- [ ] **Step 3: 编写 `scripts/dev.sh` 与 `README.md`，执行全栈端到端验证**
  1. 服务端 `.venv/bin/pytest -v` 全绿；
  2. 客户端 `npm run build` 生产构建零错误；
  3. 启动后端 FastAPI 与前端 Vite 服务，实测健康检查、13 个 Agent Spec、DuckDB 真实比对/归因/跨制度 API 及前端页面可正常响应；
  4. 提交最终代码。
