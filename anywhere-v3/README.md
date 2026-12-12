# Anywhere v3 旗舰规则集（15 条零重叠 · 交付标准版）

> 适用客户端：macOS / iOS **Anywhere v2.7+**
> 版本隔离：与旧版 `anywhere/`、`anywhere-v2/` 完全隔离，老客户零影响。
> 规则总计：**15 个文件 / 1798 条规则 / 0 跨文件重复 / 0 父子后缀吞噬**。07–15 共 9 条导入后默认/自动生效免修改，客户只需配置前 4 条 `[家宽]`（及 05/06 按需）+ 顶部内置规则。

---

## 一、工具箱 → 净化（必设项）

| 开关 | 推荐设置 | 说明 |
| :--- | :---: | :--- |
| 阻止 UDP | 关闭 | 保持默认关闭 |
| 阻止 QUIC | **阻止** *(微信视频号异常改自动)* | 消除代理节点丢弃 UDP/443 导致的 YouTube 10 秒黑屏转圈 |
| 阻止 WebRTC | **开启** | 防止浏览器泄露本地真实 IP |
| 阻止广告 | 关闭 | 交由下方 `14-Reject-China-AD.arrs` 精准拦截，避免误杀 |
| 阻止 DNS 泄漏 | **开启** | 杜绝国内运营商 DNS 泄露 |

---

## 二、顶部「内置规则」绑定表（优先级最高）

| 内置规则 | 推荐绑定 | 说明 |
| :--- | :--- | :--- |
| **默认主节点（启动台）** | **港 / 日 / 台纯 TCP 高速节点** | 承载日常浏览、YouTube 4K、GitHub、大下载（避开限速 UDP 节点） |
| **国家分流** | **`中国大陆`** | 国内网站直连 |
| **Google / X / TikTok / ChatGPT / Claude** | **主力纯净家宽** | 与 AI 生态和社交媒体统一单一纯净住宅 IP，零串 IP |
| **YouTube / Telegram / Netflix / Spotify** | **`默认`** | 大流量流媒体与 TG 不占 100M 家宽口子 |

> **Fail-Closed 兜底说明**：若将启动台「默认」设为主力家宽（防止未来未收录的新 AI/支付域名落入机房），并将 `07–11` 显式指给高速节点，`07` 已拆细 `cloudflare.com` / `githubusercontent.com` 并移除 `amazonaws.com` 及遥测父域，即使 `01–04` 留为「默认」也不会被 `07` 吞噬；仍建议同时将 `01–04` 显式绑定主力家宽形成双保险。

---

## 三：15 条远程订阅链接（直接复制导入，无需在本地手建规则）

| # | 显示名称 | 条数 | 路由绑定 | 说明 |
| :-: | :--- | :-: | :--- | :--- |
| 01 | `[家宽] AI核心与验证` | 381 | **主力家宽** | Claude/ChatGPT/Gemini/Antigravity/Grok/Cursor/Google(非YT)/X/人机校验 |
| 02 | `[家宽] 美卡与海外支付` | 104 | **主力家宽** | PayPal/Stripe/Wise/Mercury/Chase/Amex/Shopify + Apple ID/App Store 商店与内购防风控 |
| 03 | `[家宽] 海外社交媒体` | 78 | **主力家宽** | Discord/Reddit/IG/FB/WhatsApp/Threads/LinkedIn（不含 TG/X） |
| 04 | `[家宽] IP纯净度检测` | 51 | **主力家宽** | ip.net.coffee/ipleak/ping0/browserleaks/scamalytics 纯净度检测 |
| 05 | `[专属] TRAE隔离` | 23 | **新加坡单节点** *(按需)* | TRAE / TRAE SOLO 独立隔离 |
| 06 | `[专属] 加密交易所(禁美国)` | 67 | **新加坡/台湾/日本** *(禁美国)* | Binance/OKX/Bybit/Bitget/Gate/Hyperliquid/Polymarket 防美国IP清退 |
| 07 | `[高速] 开发与云服务` | 116 | **默认** *(免改)* | GitHub/npm/PyPI/Docker/AWS/CF/Vercel/Vultr + 海外 `.cn` 反误判 |
| 08 | `[高速] 大流量与游戏下载` | 116 | **默认** *(免改)* | GitHub Releases/HuggingFace/Ollama/Steam/Epic/PSN 大流量下载 |
| 09 | `[高速] 海外流媒体` | 50 | **默认** *(可按需切解锁区)* | Disney+/HBO Max/Prime Video/Hulu/Twitch/动画疯/Abema |
| 10 | `[高速] 高频极速浏览` | 46 | **默认** *(免改)* | 常见海外图文资讯与媒体 CDN |
| 11 | `[高速] 测速专用` | 19 | **默认** *(测单节点时切换)* | Speedtest/Fast/Cloudflare Speed 测速专用 |
| 12 | `[直连] Apple下载` | 29 | **直连** *(自动)* | App Store 下载/更新/iCloud CDN + APNs 推送/OCSP 证书/时间同步（商店与支付在 02 走家宽） |
| 13 | `[直连] 国内应用` | 628 | **直连** *(自动)* | 局域网 + 微信/视频号/抖音/B站/剪映/Kimi/国内银行电商全量补齐 |
| 14 | `[拒绝] 国内App去广告` | 87 | **拒绝** *(自动)* | 国内四大广告联盟 SDK + 14 家开屏竞价（零误伤，已去裸 IP） |
| 15 | `[拒绝] 拦截IPv6与防绕过` | 3 | **拒绝** *(自动)* | `::/0` 禁 IPv6 + 阻断 Apple 隐私中继（不拦国内云 HttpDNS，防萤石云/银行转圈） |

### 逐条导入链接（GitHub Raw / 国内 jsDelivr 加速）

#### 01. `[家宽] AI核心与验证`（381 条 → **主力家宽**）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/01-Home-AI-Core.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/01-Home-AI-Core.arrs`

#### 02. `[家宽] 美卡与海外支付`（104 条 → **主力家宽**）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/02-Home-Finance-Pay.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/02-Home-Finance-Pay.arrs`

#### 03. `[家宽] 海外社交媒体`（78 条 → **主力家宽**）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/03-Home-Social.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/03-Home-Social.arrs`

#### 04. `[家宽] IP纯净度检测`（51 条 → **主力家宽**）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/04-Home-IP-Check.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/04-Home-IP-Check.arrs`

#### 05. `[专属] TRAE隔离`（23 条 → **新加坡单节点** *(按需)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/05-Special-TRAE.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/05-Special-TRAE.arrs`

#### 06. `[专属] 加密交易所(禁美国)`（67 条 → **新加坡/台湾/日本** *(禁美国)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/06-Special-Crypto.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/06-Special-Crypto.arrs`

#### 07. `[高速] 开发与云服务`（116 条 → **默认** *(免改)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/07-Fast-Dev-Cloud.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/07-Fast-Dev-Cloud.arrs`

#### 08. `[高速] 大流量与游戏下载`（116 条 → **默认** *(免改)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/08-Fast-Large-Download.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/08-Fast-Large-Download.arrs`

#### 09. `[高速] 海外流媒体`（50 条 → **默认** *(可按需切解锁区)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/09-Fast-Streaming.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/09-Fast-Streaming.arrs`

#### 10. `[高速] 高频极速浏览`（46 条 → **默认** *(免改)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/10-Fast-Browse.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/10-Fast-Browse.arrs`

#### 11. `[高速] 测速专用`（19 条 → **默认** *(测单节点时切换)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/11-Fast-Speedtest.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/11-Fast-Speedtest.arrs`

#### 12. `[直连] Apple下载`（29 条 → **直连** *(自动)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/12-Direct-Apple.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/12-Direct-Apple.arrs`

#### 13. `[直连] 国内应用`（628 条 → **直连** *(自动)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/13-Direct-China-App.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/13-Direct-China-App.arrs`

#### 14. `[拒绝] 国内App去广告`（87 条 → **拒绝** *(自动)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/14-Reject-China-AD.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/14-Reject-China-AD.arrs`

#### 15. `[拒绝] 拦截IPv6与防绕过`（3 条 → **拒绝** *(自动)*）
- GitHub Raw：`https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v3/15-Reject-AntiLeak.arrs`
- 国内加速：`https://testingcf.jsdelivr.net/gh/Songxiaor/anywhere-clash-rules@main/anywhere-v3/15-Reject-AntiLeak.arrs`
