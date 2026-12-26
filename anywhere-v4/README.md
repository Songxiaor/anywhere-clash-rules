# Anywhere V4

## 12 个独立订阅

在 Anywhere 的「路由规则列表」中，每次添加下面一个 `.arrs` 链接。可以只订阅需要的组。12 组共 2,263 条规则，与 V4 模块内容相同。首次导入请按[绑定表](#第一次绑定)指定出口，特别留意 05 和 06。

**独立订阅和整包模块二选一。** 请勿与 V3 或包含相同规则的模块同时启用。更新独立订阅时，本地指定的出口会保留。

**01 家宽 · AI、Google 与身份验证**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/01-AI.arrs
```

**02 家宽 · 海外社交与内容运营**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/02-Social.arrs
```

**03 家宽 · 海外金融与支付**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/03-Finance.arrs
```

**04 家宽 · IP 质量检测**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/04-IP-Check.arrs
```

**05 专属 · TRAE**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/05-TRAE.arrs
```

**06 专属 · 加密交易所**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/06-Crypto.arrs
```

**07 高速 · 开发、云服务与日常浏览**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/07-Dev.arrs
```

**08 高速 · 大流量与游戏下载**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/08-Download.arrs
```

**09 高速 · 海外流媒体**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/09-Media.arrs
```

**10 高速 · 网络测速**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/10-Speedtest.arrs
```

**11 直连 · Apple、国内应用与局域网**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/11-Direct.arrs
```

**12 拒绝 · 广告与防绕过**

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/12-Reject.arrs
```

## 可选的整包模块

`.amod` 地址供「模块」入口使用。把它粘贴到「路由规则列表」会提示 URL 无效。使用独立订阅时跳过此项。

```text
https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v4/Anywhere-v4.amod
```

## 第一次绑定

选「规则」模式，默认主节点选主力家宽链，国家分流选中国大陆。未命中的请求也会走家宽。以下设置需在客户端完成，订阅文件无法指定你的节点。

| 内置服务 | 选择 |
| --- | --- |
| ChatGPT、Claude、X | 明确指定主力家宽 |
| Google、TikTok | 保持「默认」，不要选 PROXY 或固定节点 |
| YouTube、Telegram、Netflix、Spotify | 明确指定高速节点 |

内置服务明确指定出口后，优先级高于自定义规则。Google 和 TikTok 留在「默认」时，自定义规则才能接管谷歌下载、广告、TRAE 和国内字节服务。同一层内，更具体的域名后缀优先。

| 规则分组 | 条数 | 目标 |
| --- | ---: | --- |
| 01 家宽 · AI、Google 与身份验证 | 343 | 主力家宽 |
| 02 家宽 · 海外社交与内容运营 | 115 | 主力家宽 |
| 03 家宽 · 海外金融与支付 | 96 | 主力家宽 |
| 04 家宽 · IP 质量检测 | 51 | 同一主力家宽 |
| 05 专属 · TRAE | 24 | 独立新加坡节点 |
| 06 专属 · 加密交易所 | 67 | 符合使用地区要求的非美国节点 |
| 07 高速 · 开发、云服务与日常浏览 | 287 | 高速节点 |
| 08 高速 · 大流量与游戏下载 | 152 | 高速节点 |
| 09 高速 · 海外流媒体 | 94 | 高速节点 |
| 10 高速 · 网络测速 | 18 | 高速节点 |
| 11 直连 · Apple、国内应用与局域网 | 926 | DIRECT（首次自动） |
| 12 拒绝 · 广告与防绕过 | 90 | REJECT（首次自动） |

01–10 首次导入均为「默认」，请逐一绑定。**05、06 未绑定时也会走默认家宽**，如未配置对应出口，请先不要使用相关服务。07–10 需要明确选择高速节点。若要复现测试，四组高速和内置高速服务选同一出口。

建议开启防 DNS 泄漏，QUIC 选自动，保留 UDP。测试假设内置广告拦截、MITM 关闭，没有额外进程或其他分流规则。第 12 组会拦截 Apple 私密转送相关域名，依赖该功能时请留意。

## 国内直连更新

已安装上一版 V4 的客户端只需刷新 11，使用整包的客户端刷新模块。12 个分组、名称和链接保持原样。Google 搜索由 01 处理。请将 01 和默认主节点都选为美国家宽，内置 Google 维持「默认」。路由规则无法设置节点所在地。

11 新增 114 条域名后缀。腾讯小程序请求和存储、支付宝云上传与下载、点餐页面、支付服务、生活出行及地图资源均增加了覆盖。七牛和华为 OBS 按国内区域端点补充。第三方商户的自有域名仍会单独匹配，未命中的流量沿用默认出口。

- 腾讯、百度、高德地图的主要接口已被原有域名覆盖。新增 Apple 中国地图和高德相关域名，保留广告域名的拒绝例外。定位权限由系统和应用管理。
- 测试检查 Google 搜索、未收录域名、支付入口、商家资源和地图接口的路由。部分样本用模拟租户名验证后缀，未发起登录、下单或支付请求。
- 域名核对参考 [腾讯云开发](https://docs.cloudbase.net/api-reference/webv3/quick-start/wechat-miniprogram)、[uniCloud](https://doc.dcloud.net.cn/uniCloud/publish.html#useinmp)、[有赞](https://help.youzan.com/displaylist/detail_5_5-2-1449)、[高德](https://developer.amap.com/api/wx/gettingstarted)、[七牛](https://developer.qiniu.com/products/kodo/2-region-endpoint-fq)和[华为 OBS](https://support.huaweicloud.com/productdesc-obs/obs_03_0152.html)。

## 前一轮覆盖更新

- 11 补充 Apple 中国、iCloud 中国、系统更新、微信视频号、小红书、B 站、剪映、米家等域名。按 [Apple 网络清单](https://support.apple.com/en-us/101555) 区分系统服务与支付。保留 `pay.apple.com`、`buy.itunes.apple.com` 和带前缀的购买接口走家宽。
- 07 补充海外资讯、百科、素材和开发文档。08 补充软件镜像、容器和软件包下载。09 补充音视频、播客及 Apple TV 网页。示例中 `www.docker.com` 属于 07，`download.docker.com` 属于 08。
- 仅补明确的域名后缀。未统一改写 `.cn`、Apple、共享云存储或 CDN 的全部流量。未命中的域名仍按原绑定兜底。规则参考 [服务域名清单](https://github.com/v2fly/domain-list-community/tree/master/data) 和本机内置规则库。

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

第一条检查 12 个独立订阅与模块逐组一致，并验证模块格式、初始动作、重复规则、CIDR、域名和业务样本。第二条只读加载本机应用包内的 9 项内置服务和 CN 数据，按上表模拟匹配。其他安装路径可通过 `--db` 指定。

使用 Anywhere 3.0（444）的内置库检查了 2,206 个后缀、同等数量的子域名和 274 个独立场景。另检查 12 组的代表性规则，区分同一出口下的不同分组。预期出口按家宽、专属地区、高速、直连和拒绝区分。同一类出口内的具体节点、真实流量、DNS 解析和远端连通性需要在实际客户端另行验证。

更新时保持分组名称不变，Anywhere 按类型和组名保留本地绑定。要退回原方案，在客户端停用已导入的 V4 规则或模块并恢复原来的内置绑定和 V3 规则即可。

参考 [Anywhere 模块格式](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Module.md) 和 [分流优先级](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md)。
