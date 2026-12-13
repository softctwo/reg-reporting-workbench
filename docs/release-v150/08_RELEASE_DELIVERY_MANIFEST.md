# RegPilot 4.0（SDD v150.0 LTS）标准产品发版交付物总清单（BOM）

| 发版批次 | `SDD v150.0 LTS` | 交付日期 | 2026-12-13 |
| :--- | :--- | :--- | :--- |

---

## 1. 软件源码与工程构件清单

| 序号 | 交付物类别 | 仓库路径 | 说明 |
| :---: | :--- | :--- | :--- |
| 1 | 后端安全沙箱源码 | `server-sandbox/` | FastAPI + DuckDB + SQLite，40+ 引擎模块、8 个路由模块、230 OpenAPI 接口 |
| 2 | SDD 智能体规范库 | `server-sandbox/specs/` | 13 份 Agent YAML 契约 + 领域元数据规范 |
| 3 | 前端桌面客户端源码 | `desktop-client/` | React 19 + TypeScript + Vite 6 + Tailwind 4 + Electron |
| 4 | 桌面端安装包配置 | `desktop-client/electron-builder.yml` | 支持一键打包 macOS `.dmg` / Windows `.exe` / Linux `AppImage` |
| 5 | 离线 Docker 部署套件 | `deploy/docker-compose.yml` 等 5 文件 | 支持银行内网无外网环境 5 分钟一键拉起 |
| 6 | 信创 ARM64 K8s Helm | `deploy/helm/regpilot/` | 支持鲲鹏 ARM64 / 海光 x86、Prometheus 自动抓取 |
| 7 | 运维与验收脚本 | `Makefile`、`scripts/start_local.sh`、`scripts/regpilot_doctor.py`、`scripts/smoke_e2e.py` | 一键双端启动、环境体检 CLI、真进程 E2E 冒烟脚本 |
| 8 | 自动化测试与 CI | `server-sandbox/tests/` (20 文件) + `.github/workflows/sdd-ci.yml` | 27 Pytest + 13 Vitest + 真进程冒烟 CI 门禁 |

---

## 2. 标准产品发版交付文档清单（8+1 套）

| 编号 | 文档名称 | 路径 | 适用对象 |
| :---: | :--- | :--- | :--- |
| **01** | 《产品发版说明（Release Notes）》 | `docs/release-v150/01_RELEASE_NOTES_v150_LTS.md` | 全体干系人 / 客户科技部 |
| **02** | 《产品白皮书与系统技术架构说明书》 | `docs/release-v150/02_PRODUCT_WHITEPAPER_AND_ARCHITECTURE.md` | 架构评审 / 招投标 / 售前 |
| **03** | 《产品用户操作手册》 | `docs/release-v150/03_USER_OPERATION_MANUAL.md` | 驻场实施顾问 / 行方业务与风控 |
| **04** | 《私有化部署与运维手册》 | `docs/release-v150/04_DEPLOYMENT_AND_OPS_MANUAL.md` | 银行科技运维 / DBA / SRE |
| **05** | 《安全合规与等保 2.0 三级自查说明书》 | `docs/release-v150/05_SECURITY_AND_COMPLIANCE_WHITEPAPER.md` | 银行信息安全部 / 审计部 |
| **06** | 《OpenAPI 接口集成与二次开发指南》 | `docs/release-v150/06_API_INTEGRATION_GUIDE.md` | 二次开发 / 行内系统集成团队 |
| **07** | 《发版测试与质量验收报告（QA Sign-Off）》 | `docs/release-v150/07_TEST_AND_ACCEPTANCE_REPORT.md` | QA / 客户验收组 |
| **08** | 《标准产品发版交付物总清单（BOM）》 | `docs/release-v150/08_RELEASE_DELIVERY_MANIFEST.md` | PMO / 资产归档 |
| **附加** | 《商业银行 5 分钟 PoC 黄金演示剧本》 | `docs/BANK_POC_PLAYBOOK.md` | 售前 / 项目经理现场演示 |

> **Word 正式打印版一键生成**：运行 `python scripts/build_release_docs_docx.py` 即可将上述全部 9 份正式文档批量转换为 Word `.docx` 并打包为 `RegPilot_v150_LTS_Release_Docs_Bundle.zip`。

---

## 3. 客户交付签收确认栏

| 交付方确认（盖章/签字） | 接收方确认（银行科技部/风控部） |
| :--- | :--- |
| 交付人：__________________ | 验收人：__________________ |
| 日期：2026 年 ___ 月 ___ 日 | 日期：2026 年 ___ 月 ___ 日 |
