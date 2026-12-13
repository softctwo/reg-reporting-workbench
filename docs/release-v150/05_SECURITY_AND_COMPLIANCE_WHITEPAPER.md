# RegPilot 4.0（SDD v150.0 LTS）安全合规与等保 2.0 三级自查说明书

---

## 1. 安全架构设计原则

1. **数据不出银行内网**：支持全离线 Docker Compose / 信创 ARM64 K8s 部署，内置金融确定性语义引擎与 DuckDB 沙箱，不强制依赖任何公网大模型 API。
2. **身份认证防伪造与防爆破**：采用 PBKDF2-SHA256（100,000 次迭代加盐）存储口令，HS256 JWT 签发认证凭证；连续 5 次密码错误自动锁定账号 15 分钟（HTTP 423）。
3. **后端硬拦截 RBAC**：权限校验全部在 FastAPI HTTP 中间件强制执行；携带签名 JWT 时，后端无条件信任 JWT 内角色声明，彻底杜绝通过伪造 `X-RegPilot-Role` 请求头越权。
4. **多银行项目空间物理隔离**：基于 Python `ContextVar` 自动按 `X-RegPilot-Project-Id` 路由 SQLite 命名空间，确保跨行数据零串扰。
5. **全链路防篡改审计**：所有高危操作（登录、越权拦截、HITL 审批、台账签批、数据回滚、远程部署）均写入 SQLite 审计账本，支持导出 SHA-256 哈希链 `.docx` 与带 `#SHA256_SIGNATURE` 尾行签名的 `.csv` 合规底稿。

---

## 2. 等保 2.0 三级核心基线逐项对照表

| 编号 | 等保三级检查项 | RegPilot v150.0 LTS 落地方案 | 验证接口 / 代码位置 | 状态 |
| :--- | :--- | :--- | :--- | :---: |
| **SEC-01** | 身份鉴别与口令复杂度/防爆破 | PBKDF2-SHA256 加盐 + HS256 JWT + 5 次输错锁定 15 分钟（HTTP 423） | `app/core/auth_jwt.py` · `POST /api/auth/login` | **PASS** |
| **SEC-02** | 访问控制与最小权限隔离 | 4 角色 RBAC 矩阵（PMO / BANK_APPROVER / ETL_DEV / QA_TESTER），中间件 403 硬拦截 | `app/core/workspace_context.py` · `app/main.py` | **PASS** |
| **SEC-03** | 多租户/多项目数据隔离 | `ContextVar` 请求级隔离命名空间（`proj:{id}:{key}`） | `app/core/state_store.py` · `GET /api/workspace/context` | **PASS** |
| **SEC-04** | 安全审计与防抵赖 | 全操作入库 + SHA-256 哈希链证据报告 + 签名 CSV 导出 | `app/core/audit.py` · `GET /api/ops/audit/export.csv` | **PASS** |
| **SEC-05** | 数据脱敏与分级分类 | 遵循 JR/T 0197 金融数据安全分级，SQL 沙箱强制只读与 PII 脱敏 | `app/sandbox/sql_console.py` · `data_governance.py` | **PASS** |
| **SEC-06** | 数据备份与灾备恢复 | SQLite 原生 `backup()` 一键热备 + PMO 专属秒级回滚 | `app/core/backup_ops.py` · `POST /api/ops/backup` | **PASS** |

---

## 3. 高危操作审批红线（HITL & 四级审批）

- **单次生产部署 / SSH 远程执行**：受 SDD Agent YAML 契约 `hitl_required: true` 保护，需一次性审批令牌（One-Time Token）放行。
- **正式监管报送包 & 补录台账签发**：遵循「经办提交 → 部门复核 → 风控终审 → 行领导签发 → 已签发归档」四级电子留痕流转。
- **实时自查接口**：随时调用 `GET /api/ops/security-selfcheck` 获取 6 项基线实时核验结果（实测 100 分通过）。
