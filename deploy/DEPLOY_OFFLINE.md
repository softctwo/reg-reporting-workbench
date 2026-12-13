# RegPilot SDD v100.0 GA — 银行内网离线私有化一键部署指南

## 1. 外网构建并导出离线镜像包
```bash
cd deploy
docker compose build
docker save regpilot-sandbox:latest regpilot-web:latest | gzip > regpilot-v100-offline-images.tar.gz
```

## 2. 拷贝至银行内网 Linux 服务器并拉起（5 分钟交付）
```bash
gunzip -c regpilot-v100-offline-images.tar.gz | docker load
cd deploy
docker compose up -d
```

## 3. 访问入口
- **主实施工作台**：`http://<内网服务器IP>:8080`
- **分行免登录补录门户**：`http://<内网服务器IP>:8080/?branch_portal=LDG-001&token=<分行专属Token>`
- **后端 OpenAPI 契约文档（168+ 接口）**：`http://<内网服务器IP>:8000/docs`
