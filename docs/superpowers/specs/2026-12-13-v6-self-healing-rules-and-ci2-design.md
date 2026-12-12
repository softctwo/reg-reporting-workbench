# RegPilot v6.0 迭代 SDD 系统规格说明书（全链路自愈闭环、动态规则、版本 Diff 与 CI 2.0）

- **版本**：v6.0
- **创建日期**：2026-12-13
- **迭代范围**：
  1. **全链路“发现即建单、归因即修复”自愈闭环**：质量测试/明细对账/合规扫描/四层归因支持一键转缺陷工单（按 `project_id + ref_key + category` 自动防重）；归因页支持一键直发对应 `IT-Mapping` 的修复版 ETL HITL 审批，沙箱修复执行成功后自动闭环关联工单。
  2. **动态 SQL 监管检核规则工作室（Dynamic Rule Studio）**：自定义 SQL 检核规则持久化至 SQLite `StateStore`，支持桌面端新增、启停、删除与 DuckDB 实时执行，结果自动并入质量测试通过率与 UAT 报告。
  3. **跨版本 IT-Mapping 双版本差异比对器（Mapping Version Diff）**：上传新旧两版 17~19 列 RDM Mapping CSV，秒级输出新增/删除/属性与加工逻辑变更字段 Diff 报告及 Markdown 变更纪要。
  4. **全栈 SDD CI 门禁 2.0**：客户端新增 Vitest + Testing Library 自动化组件单测，后端新增 OpenAPI 契约完整性校验，全部纳入 `.github/workflows/sdd-ci.yml`。
