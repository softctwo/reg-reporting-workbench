# RegPilot SDD v33.0 ~ v52.0 连续 20 轮演进路线图

## 目标
在 v13.0–v32.0 基础上，围绕商业银行监管报送驻场实施的 **专项制度深水区、ETL 工程化治理、现场验收协同与全链路智能巡检** 四大主线，连续推进 20 轮版本迭代（v33.0 → v52.0），将 OpenAPI 能力矩阵扩展至 85+ 生产级接口。

## 4 大发布列车

### 列车 1：银行专项监管制度深度计算引擎（v33.0 — v37.0）
- **v33.0**：新资本办法（CAR / 巴塞尔 III）权重法 RWA 与资本充足率测算引擎 (`GET /api/specialized/rwa-car`)
- **v34.0**：人行金融基础数据 & LPR 利率报备定价合规引擎 (`GET /api/specialized/lpr-pricing`)
- **v35.0**：二代征信报文段结构校验与异议核查引擎 (`GET /api/specialized/credit-bureau`)
- **v36.0**：绿色金融（G44/G4A）与普惠小微“两增两控”专项统计引擎 (`GET /api/specialized/green-inclusive`)
- **v37.0**：1104 / EAST / 金数三制度表内表外勾稽矩阵 (`GET /api/specialized/reconcile-matrix`)

### 列车 2：企业级 ETL 工程化与数据血缘治理（v38.0 — v42.0）
- **v38.0**：字段级 SQL 血缘静态解析器 (`POST /api/engineering/sql-lineage`)
- **v39.0**：监管脏数据扫描与可回滚 SQL 清洗补丁生成器 (`GET /api/engineering/cleansing-patch`)
- **v40.0**：夜间批处理 DAG 依赖图与关键路径（CPM）分析器 (`GET /api/engineering/batch-cpm`)
- **v41.0**：源库/沙箱表结构版本漂移检测器 (`POST /api/engineering/schema-drift`)
- **v42.0**：JR/T 0197 脱敏算法工作台与明文/密文实时对比 (`GET /api/engineering/masking-preview`)

### 列车 3：监管现场实施协同与验收闭环（v43.0 — v47.0）
- **v43.0**：UAT 用户验收测试用例矩阵与签收率追踪 (`GET /api/delivery-collab/uat-cases`, `POST /api/delivery-collab/uat-cases/{case_id}/status`)
- **v44.0**：口径变更请求（CR）影响评估与审批流 (`GET/POST /api/delivery-collab/change-requests`)
- **v45.0**：银行一线实施避坑知识库与全文检索 (`GET /api/delivery-collab/playbook?q=...`)
- **v46.0**：DEV / SIT / UAT / PROD 多环境配置漂移比对器 (`GET /api/delivery-collab/env-config-diff`)
- **v47.0**：客户 UAT 验收签字单与项目结项报告 Word 导出 (`POST /api/delivery-collab/closure-report.docx`)

### 列车 4：智能巡检、性能压测与工程收口（v48.0 — v52.0）
- **v48.0**：全链路 10 项自动化智能巡检机器人 (`GET /api/patrol/run`)
- **v49.0**：百万级借据报送高峰期性能压测模拟器 (`POST /api/patrol/load-benchmark`)
- **v50.0**：全生命周期事件审计时间轴 (`GET /api/patrol/timeline`)
- **v51.0**：前端「专题监管与工程治理中心 (v33-v52)」工作台 & `Cmd+K` 命令扩展
- **v52.0**：`test_v33_v52_twenty_rounds.py` 全量契约测试、Vitest 覆盖与 CI 绿灯发布
