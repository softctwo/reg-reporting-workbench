# RegPilot · 监管报送项目实施工作台（SDD 规范驱动版）

面向商业银行监管报送项目（1104 / EAST 5.0 / 人行金融基础数据）驻场实施团队的 AI Agent 工作台，采用 **服务端安全沙箱（Server Sandbox） + 客户端桌面办公智能体（Desktop Client）** 双端隔离架构。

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
