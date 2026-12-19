# DataShine 公网上线指南

目标：获得类似 `https://120.53.88.124/xinshengdayihuodong/` 的公网访问地址，形如 `https://<你的IP>/datashine/`。

## 方案对比

| 方案 | 适用 | 地址形态 | 前置条件 |
|------|------|----------|----------|
| A. 云服务器 + nginx | 有腾讯云/阿里云等轻量服务器 | `https://<IP>/datashine/` | 一台服务器 |
| B. 内网穿透（cpolar 等） | 暂无服务器 | `https://xxx.cpolar.top` | 本机可开机运行 |
| C. 云服务器 + 域名（推荐正式用） | 有域名 | `https://datashine.你的域名/` | 域名 + ICP 备案（国内服务器） |

---

## 方案 A：云服务器部署（腾讯云轻量为例）

### 1. 服务器上安装依赖

```bash
# Ubuntu/Debian
sudo apt update && sudo apt install -y docker.io docker-compose-plugin nginx openssl
sudo systemctl enable --now docker nginx
```

### 2. 上传项目并启动

```bash
# 本机执行：把项目传上去（排除本地缓存）
git clone https://github.com/tangmingchang/DataShine.git   # 或 scp/rsync 上传
cd DataShine
cp .env.example .env && nano .env    # 填入 DEEPSEEK_API_KEY（可选但推荐）

docker compose up --build -d
docker compose ps        # 确认 gateway/analysis/crawler 三容器 Up
curl -s http://127.0.0.1:8100/api/v1/llm/status   # 本机自检
```

### 3. 自签 HTTPS 证书（IP 访问无法申请正规证书，同示例站做法）

```bash
sudo mkdir -p /etc/nginx/certs
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/nginx/certs/datashine.key \
  -out /etc/nginx/certs/datashine.pem \
  -subj "/CN=120.53.88.124"   # 换成你的 IP
```

### 4. 配置 nginx

```bash
sudo cp deploy/nginx-datashine.conf /etc/nginx/conf.d/datashine.conf
sudo nano /etc/nginx/conf.d/datashine.conf   # 把 server_name 换成你的 IP
sudo nginx -t && sudo systemctl reload nginx
```

配置文件要点（已内置）：`/datashine/` 子路径入口 + `/static/`、`/api/`、`/literature` 绝对路径同源代理（前端使用绝对路径，必须一并转发）。

### 5. 放行防火墙/安全组

腾讯云控制台 → 轻量服务器 → 防火墙：放行 **443**（和 80）。**不要**把 8100/8101/8102 直接暴露到公网，全部经 nginx 转发。

### 6. 验收清单

- [ ] `https://<IP>/datashine/` 打开工作台，样式/图标正常（说明 /static 通了）
- [ ] 导入 CSV → 总览画像正常（/api/v1/analysis 通了）
- [ ] 统计工作台跑一次检验，AI 解读出现（analysis-service + DeepSeek 通了）
- [ ] 文献页打开且 PDF 可加载
- [ ] 浏览器首次访问提示"证书不受信任"→ 属自签证书正常现象，点"继续访问"即可（与示例站相同）

### 可选加固

- 上域名 + Let's Encrypt 正规证书（`certbot --nginx -d datashine.你的域名`），消除证书警告
- `docker compose` 已配置 `restart: unless-stopped`，服务器重启自动拉起
- 需要视频里展示的完整体验，请确认 `.env` 里 `DEEPSEEK_API_KEY` 已填，否则 AI 问答自动降级规则引擎（功能不中断，界面显示"规则引擎"徽标）

---

## 方案 B：内网穿透（无服务器，当前推荐）

一键脚本（已写入 `deploy/go_public.ps1`）：

```powershell
# 前提：本机三个服务已启动（8100 在线）
powershell -ExecutionPolicy Bypass -File deploy\go_public.ps1
```

脚本优先使用 **cpolar**（国内快、免费版随机公网地址；需到 dashboard.cpolar.com 注册一次并执行 `cpolar authtoken <token>`）；未安装 cpolar 时自动回退 **localtunnel**（`npx localtunnel --port 8100`，完全免注册，但国内访客可能较慢，且访客首次打开需输入你本机的公网 IP 作为 tunnel 密码）。

注意：本机需保持开机运行；免费隧道带宽有限，演示够用。正式参赛展示建议用方案 A/C。

---

## 常见问题

| 现象 | 原因 |
|------|------|
| 页面打开了但全是白板/无样式 | /static/ 未代理，检查 nginx location |
| 请求 502 | gateway 容器未起，`docker compose logs gateway` |
| AI 解读一直显示"规则引擎" | .env 未配 DEEPSEEK_API_KEY 或服务器出网被安全组限制 |
| 微博扫码采集不可用 | crawler 容器内需 Chromium，镜像已含；但扫码二维码经 websocket 展示，公网下依赖 /api/ 代理正常 |
