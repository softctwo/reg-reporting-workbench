# RegPilot 4.0（SDD v150.0 LTS）标准产品发版说明（Release Notes）

| 文档属性 | 内容 |
| :--- | :--- |
| **产品名称** | RegPilot — 商业银行监管报送项目实施工作台 |
| **发布版本** | `SDD v150.0 LTS`（RegPilot 4.0 长期支持版） |
| **发布日期** | 2026-12-13 |
| **适用监管制度** | 1104 非现场监管 / EAST 5.0 / 人行金融基础数据 / 新资本办法 (新CAR) / 二代征信 / 绿色金融与普惠小微 |
| **接口规模** | 230 个生产级 OpenAPI 3.1 REST/SSE 接口 |
| **源码仓库** | `https://github.com/softctwo/reg-reporting-workbench`（`main` 分支） |

---

## 1. 版本定位

**SDD v150.0 LTS** 是 RegPilot 面向商业银行（城商行、农商行、股份制银行）监管报送驻场实施交付场景推出的**首个长期支持正式版（LTS）**。本版本完成了从原型工具集到企业级商业软件的完整跃迁：具备双端隔离架构、13 个 SDD YAML 契约化 AI Agent、五大核心生产力引擎、金融领域三层 ASR 增强与 Whisper LoRA 微调套件、金融等保三级安全认证、离线 Docker/信创 ARM64 K8s 部署以及真进程端到端冒烟 CI 门禁。

---

## 2. 核心版本演进里程碑（v1.0 ~ v150.0 LTS）

| 演进阶段 | 版本跨度 | 核心里程碑成果 |
| :--- | :--- | :--- |
| **底座构建** | v1.0 – v12.0 | 双端隔离架构（Server Sandbox + Desktop Client）、DuckDB 三层数仓（ODS/RDM/RPT）、13-Agent SDD 契约、HITL 审批门禁、SSH 远程部署、交付批次 V2 核对台、7 合 1 专家工具箱 |
| **监管深度化** | v13.0 – v52.0 | 40 轮专家演进：G14 大额暴露/G21 LCR/新CAR RWA/LPR/二代征信/绿色普惠计算、SQL 血缘与脏数据清洗、UAT 签收与变更审批、10 项智能巡检与压测 |
| **五大生产力中心** | v60.0 – v84.0 | 直击实施五大核心痛点：访谈抽 Mapping（含说话人转写与 `.srt/.vtt` 字幕解析）、发文编译 DQ SQL、差异五维定性与专用补录台账物化消差、过程资产跨行复用、19 件套终极结项交付包、金融 ASR 三层增强与离线 LoRA `.zip` 套件 |
| **企业化 1.0 → 2.0** | v85.0 – v120.0 | 模块化路由/引擎重构、多银行项目空间彻底隔离、HS256 JWT 认证与后端强制 RBAC、异步后台任务队列、SQLite 热备回滚、独立分行 Token 免登录补录门户、四级审批流、跨期指标异动归因、Prometheus `/api/metrics`、离线 Docker Compose & 信创 ARM64 Helm Chart |
| **3.0 GA & 4.0 LTS** | v121.0 – v150.0 | SQLite 持久化用户与 5 次输错防爆破锁定（HTTP 423）、双 CSV 大表对账台与交互式 ASR 语料校对台、报送前五维预检绿码合格证、首页 6 Tab 视觉减负 + 5 分钟 PoC 黄金动线、`Makefile`/`start_local.sh` 一键启动、CI 真进程 `uvicorn` 冒烟门禁 |

---

## 3. 本版（v150.0 LTS）重点变更

- **架构提纯**：将 `core_productivity.py` 交付工厂与 Auto-Pilot 拆分为 `CoreProdDeliveryMixin`，保持 230 个接口 100% 向后兼容。
- **首页交互升级**：重塑默认首页为 6 大清晰 Tab，底部重型工具收拢至「⑥ 实战直通车 & 报送绿码」，新增可折叠「5 分钟银行 PoC 黄金动线」引导条。
- **CI 强制真进程防线**：`.github/workflows/sdd-ci.yml` 强制执行 `scripts/regpilot_doctor.py` 与 `scripts/smoke_e2e.py`。
- **现场交付套件**：新增 `Makefile`、`scripts/start_local.sh` 与《商业银行 5 分钟 PoC 黄金演示剧本》。

---

## 4. 升级与兼容性说明

- **向后兼容**：默认项目空间（`default`）与历史 SQLite KV 键名 100% 兼容，老库可直接平滑升级。
- **已知限制**：
  - 本地 GPU 语音推理（`faster-whisper` / `FunASR`）为可选依赖，未配置时自动降级至沙箱声学模拟并明确标注 `asr_backend`。
  - 外部生产关系库（Oracle/GaussDB/PG）探活需在银行内网按需安装对应只读驱动包。
