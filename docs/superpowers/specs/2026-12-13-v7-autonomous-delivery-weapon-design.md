# RegPilot v7.0 迭代 SDD 系统规格说明书（超级交付效率引擎版）

- **版本**：v7.0
- **创建日期**：2026-12-13
- **核心目标**：面向银行监管报送驻场项目总监与一线实施顾问，打造真正可 10x 提升交付效率的四大核心利器：
  1. **AI 自然语言监管问数（NL2SQL）**：在沙箱 SQL 探查台直接输入中文业务问题，自动生成带业务注释的只读 DuckDB SQL、安全脱敏执行并支持“一键沉淀为自定义检核规则”（双模：内置金融语义 SQL 规划器 + 可选真实 LLM）。
  2. **分部门银行调研访谈提纲自动生成器（Interview Kit Generator）**：自动扫描已挂载企业级 Mapping 资产库或沙箱缺口字段，按银行部门（公司/普惠金融部、风险管理部、计划财务部、资金市场部、个人/信用卡部、信息科技部）自动聚类生成《分部门业务调研访谈提纲与缺口确认表》，支持在线预览与一键导出 Word (`.docx`)。
  3. **一键打包全套项目交付成果大礼包（One-Click Full Delivery Kit `.zip`）**：单次点击自动汇编 8 大类客户级正式交付件（BRD `.docx`、IT-Mapping `.docx`/`.xlsx`、UAT 测试报告 `.docx`、差异清单 `.xlsx`、项目周报 `.docx`、分部门访谈提纲 `.docx`、EAST5/1104/金数标准报送包 `.zip`、生产部署脚本 `deploy.sh`/`ansible-playbook.yml` 及不可篡改审计账本 `.json`）。
  4. **交互式 SVG 三层数仓血缘图谱 & 交付就绪度评分（Delivery Readiness Score）**：在总览驾驶舱与元数据视图中呈现可点击的 `ODS → RDM → RPT` 实时血缘拓扑图（带缺陷红点预警与点击直达）及动态 0~100 交付就绪度仪表盘。

## 新增 API 契约
| 方法 & 路径 | 职责 |
| :--- | :--- |
| `POST /api/sandbox/sql/nl2sql` | 将中文监管业务问题转化为 DuckDB 只读 SQL，并可选直接执行返回脱敏结果 |
| `GET /api/docs/interview-kit` & `GET /api/docs/interview-kit/export` | 生成并导出按银行部门分组的《业务调研访谈提纲与缺口确认表》(JSON/Markdown/`.docx`) |
| `GET /api/delivery/full-kit.zip` | 一键打包下载全套 8 大类项目交付成果大礼包 (`.zip`) |
| `GET /api/project/readiness` | 实时计算项目交付就绪度评分（0~100）与分项健康度指标 |
