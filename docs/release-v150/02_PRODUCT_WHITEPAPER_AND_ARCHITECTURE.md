# RegPilot 4.0（SDD v150.0 LTS）产品白皮书与系统技术架构说明书

---

## 1. 产品定位与核心价值

商业银行监管报送实施项目长期面临五大效率瓶颈：**需求访谈口径模糊导致 IT-Mapping 返工、监管发文人工拆解校验规则耗时、测试数据差异归因扯皮与手工台账缺失、项目过程资产无法跨行复用、结项交付文档编写繁重**。

RegPilot 采用 **SDD（Spec-Driven Development，规范驱动开发）** 与 **AI Agent 多智能体编排** 模式，将上述五大环节串联为可验证、可审计、可私有化部署的端到端交付工作台，实测可将单期城商行/农商行监管项目实施效率提升 **2.5x ~ 3.8x**。

---

## 2. 双端隔离总体架构

```mermaid
flowchart TB
    subgraph Client["客户端桌面办公智能体 (Desktop Client · React 19 + Vite + Electron)"]
        UI["6 大核心工作区 + 5分钟 PoC 动线 + Cmd+K 命令面板"]
        Portal["免登录 Token 分行独立补录门户 (?branch_portal=...)"]
        Copilot["右侧多 Agent SSE 协同副驾驶 + HITL 签批弹窗"]
    end

    subgraph Security["安全与多租户网关层 (FastAPI Middleware)"]
        JWT["HS256 JWT 验签 + PBKDF2 防爆破 (5次锁定423)"]
        RBAC["后端强制 RBAC 权限拦截 (PMO/APPROVER/ETL/QA)"]
        ISO["ContextVar 多银行项目空间隔离 (X-RegPilot-Project-Id)"]
    end

    subgraph Sandbox["服务端安全沙箱 (Server Sandbox · FastAPI + 230 OpenAPI)"]
        Spec["13 份 SDD Agent YAML 契约引擎 + 双模 LLM 路由"]
        Core["五大核心生产力引擎 (访谈/发文DQ/五维差异与补录/资产/19件套文档)"]
        ASR["金融三层 ASR 增强引擎 (热词/音近纠偏/Whisper LoRA 套件)"]
        Gov["四级审批流 + 五维预检绿码 + 跨期异动归因 + 异步 Job Queue"]
    end

    subgraph Data["持久化与可观测层"]
        DuckDB["DuckDB 三层数仓沙箱 (ODS → RDM → RPT)"]
        SQLite["SQLite 状态库 + SHA-256 哈希链审计 + 一键热备快照"]
        Prom["Prometheus /api/metrics + 离线 Docker / 信创 ARM64 Helm"]
    end

    Client -->|"REST / SSE (Bearer JWT)"| Security
    Security --> Sandbox
    Sandbox --> Data
```

---

## 3. 核心技术栈与信创适配矩阵

| 架构层次 | 核心技术选型 | 信创与银行内网适配能力 |
| :--- | :--- | :--- |
| **前端桌面端** | React 19 + TypeScript 5 + Vite 6 + Tailwind CSS 4 + Electron | 支持 macOS / Windows / 统信 UOS / 麒麟桌面打包，前端首包仅 `40 kB` |
| **后端沙箱** | Python 3.9~3.11 + FastAPI + Uvicorn + Pydantic v2 | 零外部重型依赖，支持离线 Wheel 包安装 |
| **分析型沙箱库** | DuckDB（列式内存/文件引擎） | 支持模拟百万级借据跑批与 4 方言 SQL（GaussDB/Oracle DM8/Hive/DuckDB）编译 |
| **状态与审计库** | SQLite 3（原生 `backup()` 热备） | 支持多银行项目命名空间隔离与秒级快照回滚 |
| **AI 与语音引擎** | 双模 LLM（内置金融引擎 + OpenAI/DeepSeek/内网 vLLM）+ ASR 三层增强 | 支持纯内网无外网运行；支持导出单卡 24GB 离线 Whisper LoRA 微调包 |
| **容器与编排** | Docker Compose + Nginx + Kubernetes Helm Chart | 支持 **鲲鹏 ARM64 / 飞腾 / 海光 x86_64** 多架构私有化部署 |

---

## 4. 13 个 SDD 智能体契约全景

所有 Agent 均由 `server-sandbox/specs/agents/*.yaml` 声明式定义（包含角色提示词、输入输出 Schema、绑定工具与 HITL 审批红线）：
- **分析层（01–02）**：监管发文解读 Agent、元数据业务分析与血缘 Agent
- **研发与测试层（03–06）**：IT-Mapping & ETL 造数 Agent、监管数据质量测试 Agent、初始化与历史比对 Agent、明细数据比对分析 Agent
- **治理与合规层（07–09）**：数据问题归因穿透 Agent、监管数据合规分析 Agent、跨监管制度校验 Agent
- **交付与运维层（10–13）**：项目交付文档生成 Agent、项目周报生成 Agent、智能一键应用部署 Agent（HITL）、AI SSH 远程运维部署 Agent（HITL）
