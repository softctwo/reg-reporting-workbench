# RegPilot v4.0 迭代 SDD 系统规格说明书（智能补全、影响反查、批量出包与持久化）

- **版本**：v4.0
- **创建日期**：2026-12-13
- **迭代范围**：
  1. **DS 字典映射自动编译与按制度批量出包**：解析 `DS字典映射.csv` 自动生成标准 `CASE WHEN` 码值转换逻辑并注入生产级 ETL SQL；支持按监管制度一键导出 `.zip` 批量制品包（含全部 `.sql` 脚本 + `gap_report.xlsx` 缺口清单）。
  2. **AI 缺口 Mapping 智能补全引擎**：基于全行已映射表知识索引 + `DS字典映射` + 字段名/中文名语义匹配，为未映射字段生成带置信度与来源依据的推荐映射，支持单条/批量一键采纳并实时提升覆盖率。
  3. **ODS/DWD 源表变更影响反查（Impact Analysis）**：输入任意源系统表名或字段名，秒级穿透下游所有受影响的 RDM 模型表、字段与 1104/EAST5/人行金数/新CAR 报送表。
  4. **本地 SQLite 持久化工作区（`StateStore`）**：持久化挂载目录、已采纳的 Mapping 补全覆盖、IT-Mapping 编辑与审计账本至本地 `.regpilot_state.db`（被 `.gitignore` 忽略），重启服务端自动恢复工作状态。

## 新增 API 契约
| 方法 & 路径 | 职责 |
| :--- | :--- |
| `GET /api/mapping-catalog/export-bundle.zip?regime=...` | 按制度批量导出生产 ETL SQL 脚本与缺口 Excel 打包 `.zip` |
| `GET /api/mapping-catalog/tables/{table_name}/recommendations` | 为指定 RDM 表的未映射字段生成 AI 推荐源表/源字段/加工逻辑 |
| `POST /api/mapping-catalog/tables/{table_name}/adopt` | 采纳一条或多条 AI 推荐映射，实时刷新覆盖率并持久化 |
| `GET /api/mapping-catalog/impact?query=...` | ODS/DWD 源表或字段变更影响反查分析 |
| `GET /api/mapping-catalog/sources` | 列出已挂载资产库中的所有上游 ODS/DWD 源表清单 |
