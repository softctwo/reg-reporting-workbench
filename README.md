# RegPilot · 监管报送项目实施工作台（SDD v2.0 规范驱动版）

面向商业银行监管报送项目（1104 / EAST 5.0 / 人行金融基础数据）驻场实施团队的 AI Agent 工作台，采用 **服务端安全沙箱（Server Sandbox） + 客户端桌面办公智能体（Desktop Client）** 双端隔离架构。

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
