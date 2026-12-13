# RegPilot 4.0（SDD v150.0 LTS）发版测试与质量验收报告（QA Sign-Off）

| 报告属性 | 内容 |
| :--- | :--- |
| **被测版本** | `SDD v150.0 LTS`（Git Commit `4c502a8`） |
| **验收日期** | 2026-12-13 |
| **CI 流水线编号** | GitHub Actions `#49071627195`（双通道全绿 `success`） |
| **综合验收结论** | **PASS — 达到长期支持版（LTS）准予发版标准** |

---

## 1. 全量自动化测试执行结果汇总

| 测试类别 | 执行命令 / 环境 | 用例数 | 通过数 | 失败 / 警告 | 耗时 | 结论 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **后端 SDD 契约与全链路 API 测试** | `PYTHONPATH=. pytest -v` (Python 3.9/3.11) | 27 | 27 | 0 / 0 | ~13s | **PASS** |
| **前端组件与核心交互单测** | `npm test` (Vitest 5.1.2 + React 19) | 13 | 13 | 0 / 0 | 0.69s | **PASS** |
| **前端 TypeScript 编译与生产构建** | `tsc -b && vite build` (Vite 6.4.6) | 全仓 1,617 模块 | 100% | 0 / 0 | 0.90s | **PASS** |
| **现场部署环境体检 CLI** | `python scripts/regpilot_doctor.py` | 8 项基线 | 8 | 0 | <1s | **PASS** |
| **真进程 Uvicorn 端到端冒烟** | `python scripts/smoke_e2e.py` | 全链路 5 步 | 5 | 0 | ~2s | **PASS** |
| **GitHub Actions 云端双通道 CI** | `ubuntu-latest` (Python 3.11 + Node 22) | 2 Jobs | 2 | 0 | 38s | **PASS** |

---

## 2. 关键质量与安全验证点明细

1. **安全与权限验证（`test_v85_v88_phase1.py`、`test_v101_v105_security_ops.py`、`test_v121_v140_regpilot3.py`）**：
   - 验证伪造 JWT 签名返回 `HTTP 401`；
   - 验证携带 `ETL_DEV` 签名 JWT 并伪造 `X-RegPilot-Role: PMO` 请求头仍被后端硬拦截返回 `HTTP 403`；
   - 验证连续 5 次错误口令触发账号自动锁定返回 `HTTP 423`，PMO 解锁后恢复正常登录；
   - 验证不同银行项目空间（`default` vs `suzhou_bank`）数据严格隔离零泄漏。
2. **核心业务闭环验证（`test_v60_core_productivity.py`、`test_v89_v100_phases.py`、`test_v106_v120_regpilot2.py`）**：
   - 验证 `.srt` 字幕上传与 `.wav` 音频流水线自动纠偏 `欧迪斯考龙 → ods_core_loan`、`意思特5.0 → EAST 5.0`；
   - 验证免登录分行 Token 门户提交后实时翻转总行完成率至 `100%`；
   - 验证外部 SQLite 只读 DSN 探活、双 CSV 主键对账、四级审批流完整流转至 `已签发归档`；
   - 验证报送前五维预检绿码实时颁发 `CERT-2026Q4-*` 合格证与 `230` 个 OpenAPI 端点。
3. **前端包体与性能门禁**：
   - 主入口 `index.js` = `40.86 kB`（gzip `12.20 kB`），旗舰视图分包 `views-flagship.js` = `99.46 kB`，零超限告警。

---

## 3. 发版准出签字确认

| 角色 | 验收意见 | 签字 | 日期 |
| :--- | :--- | :---: | :---: |
| **研发负责人** | 代码模块化清晰、230 API 契约完整、零编译警告，同意发版 | RegPilot Team | 2026-12-13 |
| **质量保证 (QA)** | 27 Pytest + 13 Vitest + 真进程冒烟 + CI `#49071627195` 全绿，准予发布 | QA Gate | 2026-12-13 |
| **产品 / PMO** | 满足商业银行监管实施现场交付与 PoC 演示全部要求，批准发布 v150.0 LTS | PMO Lead | 2026-12-13 |
