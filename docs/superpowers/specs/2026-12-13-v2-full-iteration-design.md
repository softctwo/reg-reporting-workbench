# RegPilot v2.0 迭代 SDD 系统规格说明书（A+B+C+D 全向升级）

- **版本**：v2.0
- **创建日期**：2026-12-13
- **迭代范围**：
  - **方向 A（真实办公文件闭环）**：本地 `.docx`/`.txt`/`.md` 监管发文导入解析、IT-Mapping 在线编辑与 SQL Diff 试跑、本地 `.csv`/`.xlsx` 双表上传 DuckDB 动态比对、真实导出标准 `.docx`（交付文档/周报）与 `.xlsx`（IT-Mapping/差异清单）。
  - **方向 B（多 Agent 端到端编排流水线）**：`Policy-to-Deploy` 可视化 DAG 编排引擎（串联 01→13 Agent，高危节点自动挂起 HITL 门禁，签批后一键恢复）+ `DualModeLlmEngine` 升级支持 OpenAI-compatible 多轮 Function Calling。
  - **方向 C（沙箱 SQL 探查台 & SSH 故障自愈演练）**：受控只读脱敏 SQL 查询控制台（强拦截 DML/DDL 写语句 + 敏感客户名脱敏 + 全量审计）+ SSH 故障注入演练（端口冲突/磁盘满/Flyway 校验失败 → AI 日志诊断 → 一键自愈/回滚）+ `deploy.sh` / Ansible Playbook 自动生成。
  - **方向 D（GitHub Actions SDD 契约 CI 门禁）**：`.github/workflows/sdd-ci.yml` 自动校验 13 份 Agent YAML 规范、运行服务端 `pytest` 全套测试与客户端 `tsc -b && vite build`。

## 新增核心 API 契约

| 方法 & 路径 | 所属方向 | 职责 |
| :--- | :-: | :--- |
| `POST /api/workspace/policies/import` | A | 上传 `.docx`/`.txt`/`.md` 或提交原文，解析为结构化监管发文与条款 |
| `POST /api/sandbox/etl/preview-diff` | A | 在线编辑 IT-Mapping 表达式后对比 SQL Diff 并在 DuckDB 中 dry-run 试跑 |
| `POST /api/sandbox/reconcile/upload-compare` | A | 上传两份本地 `.csv`/`.xlsx` 报表或明细文件，DuckDB 动态建表执行真实对账 |
| `GET /api/docs/delivery/{doc_type}/export` | A | 导出真实 `.docx` Word 交付文档（带标题层级、项目元信息与规范表格） |
| `GET /api/docs/weekly/export` | A | 导出真实 `.docx` 项目周报 |
| `GET /api/workspace/mappings/export.xlsx` | A | 导出标准 Excel IT-Mapping 映射规范表 |
| `GET /api/sandbox/reconcile/detail/export.xlsx` | A | 导出明细对账差异清单 Excel（带高亮标记） |
| `GET /api/workflow/dag` & `POST /api/workflow/dag/run` (SSE) | B | 获取并流式执行 `Policy-to-Deploy` 多 Agent 端到端 DAG 编排流水线 |
| `POST /api/sandbox/sql/query` | C | 在 DuckDB 沙箱执行受控只读 SQL（写语句拦截 + 可选客户名脱敏 + 审计记录） |
| `POST /api/deploy/ssh/execute`（扩展 `fault_inject`） | C | 支持故障注入演练（`port_conflict`/`disk_full`/`flyway_checksum`）与 AI 日志诊断 |
| `GET /api/deploy/scripts/{host_id}` | C | 自动生成目标主机的 `deploy.sh` 与 `ansible-playbook.yml` 部署制品 |
