# RegPilot 4.0（SDD v150.0 LTS）私有化部署与运维手册

---

## 1. 运行环境与硬件规格建议

| 部署模式 | 最低配置 | 推荐生产配置 | 适用场景 |
| :--- | :--- | :--- | :--- |
| **单机驻场笔记本 / PoC** | 4C 8G / 10GB 磁盘 | 8C 16G / 50GB SSD | 现场调研、PoC 演示、个人顾问使用 |
| **银行内网 Docker 私有化** | 4C 8G Linux (x86/ARM64) | 8C 32G Linux + 200GB 卷 | 20~50 人跨部门联合实施、分行免登录填报 |
| **离线 Whisper LoRA 微调节点** | 可选 | 单张 NVIDIA A10 / RTX 4090 (24GB VRAM) | 行内专属会议语音 ASR 微调训练 |

---

## 2. 方式一：本地开发 / 现场一键启动

```bash
# 1. 环境体检（检查 Python / DuckDB / 依赖 / 磁盘）
make doctor

# 2. 一键拉起后端沙箱 (8000) + 前端工作台 (5173)
make dev

# 3. 执行真进程端到端冒烟验收
make smoke
```

---

## 3. 方式二：银行内网离线 Docker Compose 一键部署

### 3.1 外网构建与导出离线镜像包
```bash
cd deploy
docker compose build
docker save regpilot-sandbox:latest regpilot-web:latest | gzip > regpilot-v150-lts-offline.tar.gz
```

### 3.2 内网无外网环境导入并启动
```bash
gunzip -c regpilot-v150-lts-offline.tar.gz | docker load
cd deploy
docker compose up -d
```
- 主工作台入口：`http://<内网IP>:8080`
- 分行免登录补录门户：`http://<内网IP>:8080/?branch_portal=LDG-001&token=<Token>`
- OpenAPI 文档：`http://<内网IP>:8000/docs`

---

## 4. 方式三：信创 Kubernetes（ARM64 鲲鹏 / 海光）Helm 部署

Helm Chart 位于 `deploy/helm/regpilot/`：
```bash
helm upgrade --install regpilot deploy/helm/regpilot \
  --namespace reg-reporting --create-namespace \
  --set architecture=arm64 \
  --set image.backend.tag=v150.0-lts
```

---

## 5. 关键环境变量清单

| 变量名 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `REGPILOT_JWT_SECRET` | 内置开发密钥 | **生产必改**：32 位以上随机字符串，用于 HS256 JWT 签名 |
| `REGPILOT_JWT_TTL` | `43200` (12h) | JWT Token 有效时长（秒） |
| `REGPILOT_ASR_URL` | 空（沙箱模拟） | 行内私有化 Whisper/FunASR HTTP 推理地址 |
| `REGPILOT_LDAP_URL` | 空 | 行内 AD/LDAP 统一认证地址（可选） |

---

## 6. 日常运维、热备恢复与监控告警

1. **SQLite 一键热备与秒级回滚**：
   - 在顶部「等保/任务」弹窗或调用 `POST /api/ops/backup` 随时创建一致性热备快照（保存于 `backups/BKP-*.db`）。
   - 出现误操作时，PMO 角色调用 `POST /api/ops/restore/{backup_id}` 实现秒级回滚。
2. **Prometheus 生产监控**：
   - 采集端点：`GET /api/metrics`（Helm Chart 已内置 `prometheus.io/scrape: "true"` 注解）。
   - 核心指标：`regpilot_sandbox_tables_total`、`regpilot_audit_entries_total`、`regpilot_async_jobs_total`、`regpilot_build_info`。
3. **常见故障排查**：
   - 启动异常先跑 `python scripts/regpilot_doctor.py` 定位缺失依赖或磁盘告警；
   - 出现 `HTTP 423` 表示账号连续 5 次密码输错被防爆破锁定，由 PMO 调用解锁接口或等待 15 分钟自动解锁。
