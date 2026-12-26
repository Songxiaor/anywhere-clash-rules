# Anywhere V4

一个用于 Anywhere 3.0 的路由模块，共 12 组、1,810 条规则。以 [V3](../anywhere-v3/) 为基础，V4 单独维护。模块不含代理节点、订阅凭据、MITM 脚本或证书。

**请在准备切换时再导入。** 模块可能在导入后立即启用。先断开 Anywhere 的隧道，再导入、完成绑定并检查，最后按需连接。避免同时启用旧版散装规则与 V4。

在「模块」里添加远程订阅，使用下面的地址。使用远程订阅可获取后续更新。

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/Anywhere-v4.amod
```

## 第一次绑定

选「规则」模式，默认主节点选主力家宽链，国家分流选中国大陆。未命中的请求也会走家宽。以下设置需在客户端完成，模块文件无法指定你的节点。

| 内置服务 | 选择 |
| --- | --- |
| ChatGPT、Claude、X | 明确指定主力家宽 |
| Google、TikTok | 保持「默认」，不要选 PROXY 或固定节点 |
| YouTube、Telegram、Netflix、Spotify | 明确指定高速节点 |

内置服务明确指定出口后，优先级高于模块。Google 和 TikTok 留在「默认」时，模块才能接管谷歌下载、广告、TRAE 和国内字节服务。同一层内，更具体的域名后缀优先。

| 模块分组 | 条数 | 目标 |
| --- | ---: | --- |
| 01 家宽 · AI、Google 与身份验证 | 343 | 主力家宽 |
| 02 家宽 · 海外社交与内容运营 | 115 | 主力家宽 |
| 03 家宽 · 海外金融与支付 | 96 | 主力家宽 |
| 04 家宽 · IP 质量检测 | 51 | 同一主力家宽 |
| 05 专属 · TRAE | 24 | 独立新加坡节点 |
| 06 专属 · 加密交易所 | 67 | 符合使用地区要求的非美国节点 |
| 07 高速 · 开发、云服务与日常浏览 | 162 | 高速节点 |
| 08 高速 · 大流量与游戏下载 | 116 | 高速节点 |
| 09 高速 · 海外流媒体 | 61 | 高速节点 |
| 10 高速 · 网络测速 | 18 | 高速节点 |
| 11 直连 · Apple、国内应用与局域网 | 667 | DIRECT（首次自动） |
| 12 拒绝 · 广告与防绕过 | 90 | REJECT（首次自动） |

01–10 首次导入均为「默认」，请逐一绑定。**05、06 未绑定时也会走默认家宽**，如未配置对应出口，请先不要使用相关服务。07–10 需要明确选择高速节点。若要复现测试，四组高速和内置高速服务选同一出口。

建议开启防 DNS 泄漏，QUIC 选自动，保留 UDP。测试假设内置广告拦截、MITM 关闭，没有额外进程或其他分流规则。第 12 组会拦截 Apple 私密转送相关域名，依赖该功能时请留意。

## 与 V3 的区别

- 把日常浏览并入开发与云服务，Apple 和国内应用合为直连，广告和防绕过合为拒绝。X 相关规则归到社交组，AI、社交和支付仍共用家宽。
- 把 `ggpht.com`、`gvt1.com`、`gvt2.com` 和 `nflxvideo.net` 归入流媒体。补充 TikTok、YouTube 和 TRAE 的关键域名。部分服务使用共享域名，域名命中无法区分发起请求的应用。
- Apple 账号认证、商店入口、下载和系统服务使用直连，保留 `buy.itunes.apple.com`、`pay.apple.com` 等支付例外。移除容易误匹配 OneSignal 的 `signal` 关键词，保留 Signal 专用后缀。
- 保留 `::/0`，移除 5 个更具体的 IPv6 代理网段，防止其盖过拒绝规则。这会拒绝命中该规则的 IPv6 地址连接。它不支持按地区分别控制 DNS AAAA 结果。
- 内置 Netflix 可能接管 `fast.com`。单独切换测速组时建议用 `speed.cloudflare.com`。IP 检测站只显示该站的出口，其他服务请看 Anywhere 请求记录。

## 离线复测

在仓库根目录执行，使用 Python 3.10 或更高版本，仅使用标准库，不联网，也不连接代理。

```sh
python3 anywhere-v4/check.py
python3 anywhere-v4/check.py --db "/Applications/Anywhere.app/Wrapper/Anywhere.app/AnywhereRules_AnywhereRules.bundle/Rules.db"
```

第一条验证模块格式、初始动作、重复规则、CIDR、域名和业务样本。第二条只读加载本机应用包内的 9 项内置服务和 CN 数据，按上表模拟匹配。其他安装路径可通过 `--db` 指定。

首次发布使用 Anywhere 3.0（444）的内置库检查了 1,753 个后缀、同等数量的子域名和 97 个独立场景。预期出口按家宽、专属地区、高速、直连和拒绝区分。同一类出口内的具体节点、真实流量、DNS 解析和远端连通性需要在实际客户端另行验证。

更新时保持分组名称不变，Anywhere 按类型和组名保留本地绑定。要退回原方案，在客户端停用 V4 并恢复原来的内置绑定和 V3 规则即可。

参考 [Anywhere 模块格式](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Module.md) 和 [分流优先级](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md)。
