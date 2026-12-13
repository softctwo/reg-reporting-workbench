# RegPilot 4.0（SDD v150.0 LTS）OpenAPI 接口集成与二次开发指南

> 完整交互式 Swagger 文档地址：`http://<host>:8000/docs`  
> OpenAPI 3.1 JSON 契约地址：`http://<host>:8000/openapi.json`（实测共 **230** 个生产级接口）

---

## 1. 认证与标准请求头规范

| HTTP Header | 是否必填 | 说明 |
| :--- | :---: | :--- |
| `Authorization` | 生产必填 | `Bearer <HS256_JWT>`，通过 `POST /api/auth/login` 获取 |
| `X-RegPilot-Project-Id` | 可选 | 多银行项目隔离空间 ID（默认 `default`，如 `jiangnan_rcb`） |
| `X-RegPilot-Role` | 沙箱可选 | 仅在无 JWT 的开发演示模式下生效；携带 JWT 时以签名角色为准 |

**响应追踪头**：后端所有响应均自动回传 `X-RegPilot-Active-Project` 与 `X-RegPilot-Active-Role`。

---

## 2. 9 大模块化路由组全景

| 路由模块 | 文件路径 | 核心覆盖领域 |
| :--- | :--- | :--- |
| **核心平台与沙箱** | `app/api/routes.py` | 健康检查、13-Agent SSE 执行、HITL、DuckDB SQL 探查、Mapping 目录、报文出包、交付批次 V2、专家套件与 v13-v32 监管分析 |
| **五大生产力与 ASR** | `app/api/routers/core_prod_router.py` | 访谈抽 Mapping、字幕上传、ASR 三层增强与 LoRA `.zip`、发文 DQ 编译、五维差异定性、补录台账、19 件套文档工厂、多项目空间 |
| **专项制度与工程** | `app/api/routers/specialized_router.py` | 新CAR RWA、LPR、二代征信、绿色普惠、SQL 血缘、脏数据清洗、UAT 签收、智能巡检与压测 |
| **Phase 2 深度 AI** | `app/api/routers/phase2_router.py` | 双模 LLM 语义抽取、`.wav/.mp3` 音频转写流水线、本地 RAG 跨库判例检索、ASR 语料人工核定 |
| **Phase 3 生产桥梁** | `app/api/routers/phase3_router.py` | 免登录 Token 分行补录门户、外库只读采样 DQ、外部 DSN 真实探活、双 CSV 大表对账、政策变更六层血缘穿透 |
| **战役一安全运维** | `app/api/routers/v2_security_ops_router.py` | HS256 JWT 登录、异步后台 Job Queue、SQLite 热备快照与回滚、SHA-256 签名审计 CSV 导出 |
| **战役三/四企业治理** | `app/api/routers/v2_enterprise_router.py` | 银行四级审批流、跨期指标异动归因与 `.docx`、SQL 性能与索引顾问、Prometheus `/api/metrics`、等保自查 |
| **RegPilot 3.0 平台** | `app/api/routers/v3_platform_router.py` | 持久化用户增改禁与防爆破解锁、企业 SSO 适配清单、报送前五维预检绿码合格证、同业基准对标、窗口期指挥大屏 |

---

## 3. 高频接口调用示例

### 3.1 获取 JWT 并执行报送前五维预检绿码
```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"pmo","password":"RegPilot@2026"}' | jq -r .access_token)

curl -s -X POST http://127.0.0.1:8000/api/v3/precheck/run \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"table_name":"rpt_east5_xdjj","regime":"EAST 5.0"}' | jq .
```

### 3.2 提交异步后台任务并轮询进度
```bash
JOB_ID=$(curl -s -X POST http://127.0.0.1:8000/api/jobs/submit \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"job_type":"policy_impact_scan","title":"新制度影响扫描"}' | jq -r .job_id)

curl -s http://127.0.0.1:8000/api/jobs/$JOB_ID | jq .
```

---

## 4. 标准 HTTP 状态码规范

- `200 OK`：业务执行成功
- `400 Bad Request`：参数校验失败或业务前置条件不满足
- `401 Unauthorized`：账号密码错误、JWT 签名非法或 Token 已过期
- `403 Forbidden`：RBAC 角色越权拦截、账号已禁用或分行 Token 无效（同步记录审计）
- `404 Not Found`：目标台账、审批单、快照或任务 ID 不存在
- `423 Locked`：连续 5 次密码错误触发防爆破锁定（15 分钟）
