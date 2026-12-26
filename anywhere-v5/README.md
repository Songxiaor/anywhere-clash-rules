# Anywhere V5

12 个独立的路由规则列表。与 V3、V4 分开维护。只导入需要的 V5 文件，不要与旧版本或同内容的模块叠加。每个链接都可以单独复制到「路由规则列表」的订阅入口。

## 首次绑定

使用规则模式。默认主节点选美国家宽，所有未命中的请求也会用这个出口。订阅中没有节点、密钥或个人数据。01 至 09 的导入动作为默认，必须在客户端指定下表出口。10 和 11 初次设为直连，12 初次设为拒绝。刷新保留客户端已有选择，不能用订阅远程纠正错误的绑定。

| 订阅 | 建议绑定 | 覆盖范围 |
| --- | --- | --- |
| [01-AI.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/01-AI.arrs) | 美国家宽 | 海外 AI、语音和文件服务 |
| [02-Auth-Google.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/02-Auth-Google.arrs) | 美国家宽 | Google 搜索、身份验证、跨区共享云服务 |
| [03-Social.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/03-Social.arrs) | 美国家宽 | 海外社交与内容运营 |
| [04-Finance.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/04-Finance.arrs) | 美国家宽 | 海外金融与支付 |
| [05-TRAE.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/05-TRAE.arrs) | 新加坡专线 | TRAE |
| [06-Crypto.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/06-Crypto.arrs) | 美国家宽 | 加密资产平台，含 Infini、Bybit、Bitget 等 |
| [07-Global.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/07-Global.arrs) | 高速 | 海外浏览、开发、测速 |
| [08-Download.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/08-Download.arrs) | 高速 | 下载、软件源、游戏 |
| [09-Media.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/09-Media.arrs) | 高速 | 海外流媒体 |
| [10-Apple-LAN.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/10-Apple-LAN.arrs) | DIRECT | Apple 系统服务、局域网 |
| [11-China.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/11-China.arrs) | DIRECT | 国内应用、国内云 |
| [12-Reject.arrs](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/anywhere-v5/dist/12-Reject.arrs) | REJECT | 广告与风险拦截 |

- 内置 ChatGPT、Claude、X 指定同一主力家宽。YouTube、Spotify、Telegram 指定高速。Google、TikTok、Netflix 保持「默认」，不要选择 PROXY。测试假设内置广告拦截和 MITM 关闭，没有额外进程或场景覆盖。具体节点是否满足服务使用条件需自行确认。
- 优先减少意外直连时，建议关闭内置的中国大陆绕过，以 10、11 的显式命中为准。开启中国大陆绕过可以补充国内长尾服务，但也会引入模糊匹配。测试特意记录了 `aliyun` 子串在合成无关域名上的误判。国内商户自有域名没有被识别时仍可能走默认出口。按实际访问补充域名，不要用整个浏览器或所有云服务强制直连。
- 开启防 DNS 泄漏，保留 UDP。不要让 Wi-Fi 场景和网关探测覆盖规则模式。切换订阅、更新节点或改动链路后都要重新核实默认出口、各组指派及实际请求。没有可用的 05 或 06 节点时先不要使用对应服务。
- 06 的出口绑定适用于整组，也包括币安和 OKX。请在各设备核对绑定。05、06 均须遵守服务条款与地区限制，线路可用不代表具备使用资格。

## 重点取舍

- Google 搜索、Google 登录、GitHub 与 Copilot 登录用家宽。专属 AI 接口和语音由 01 接管。GitHub 的同名站点访问也跟随家宽，codeload、Release 资源、Google 下载和 YouTube 媒体仍可走高速。去掉 IP 检测的强制绑定，测速并入 07。只看检测网站的结果无法判断另一条连接的出口。
- 02 还接管部分跨区共享存储，包括 Azure Blob、阿里云、腾讯云、华为云 OBS 相关父域和七牛上传。国内确认的子域交给 11，境外 OSS、COS 交给 02。V4 回归集保留 274 个目标，其中 github.com 从高速转家宽，aliyuncs.com 从直连转家宽，币安、OKX 和 Bybit 的测试域名随 06 改用家宽。共享后缀会影响其他租户。自动监控中的星号用测试主机替换，无法证明未来所有租户都覆盖。
- 微信、支付宝小程序、第三方支付、地图、国内 AI 和生活服务使用 11。Apple 系统服务和局域网使用 10。Apple 付款接口仍在 04，OpenAI 和 Apple 共用的 humb.apple.com 在 02。12 保留对 mask.icloud.com、mask-h2.icloud.com 和 IPv6 字面地址的拒绝规则，可能影响 iCloud 私密转送。IPv6 规则只在隧道接管对应流量时有效。
- 默认家宽与断线阻断是两个不同的能力。订阅无法拦截隧道退出后的流量，也无法保证节点被删除时不更换出口。登录前应另验 IPv4 / IPv6、浏览器 DNS 与 WebRTC、WebSocket、上传、语音 UDP 3478 和 TCP 443、休眠唤醒、断开重连及网络切换。验证不要使用真实支付和敏感内容。不能仅据静态测试推断可用性或账号安全。

## 更新与核对

[每日任务](https://github.com/Songxiaor/anywhere-clash-rules/actions/workflows/anywhere-v5.yml) 计划每天北京时间 05:17 运行，也支持手动触发。推送和 PR 执行只读测试。每日及手动更新只在 main 发布。

1. [四份依赖清单](reports/endpoints.json) 跟踪 OpenAI、GitHub Copilot、Claude Code 和 Google Antigravity 官方文档。发现新增或移除、无法访问或格式异常时，任务报告差异并停止自动发布。审核域名用途、调整业务源与测试后，才可手动执行 `python3 tools/watch.py --snapshot` 更新基线。其他服务由人工维护。
2. [OpenAI 官方语音地址](https://openai.com/chatgpt-voice.json) 可自动刷新。校验时间、地址格式、数量、版本与增删幅度。仅接受公网 IPv4 /32。变化超过上次条目数的 20% 需复核。IP 规则不区分端口。健康检查通过后才将快照、01 和摘要一起提交，失败保留上一版。已发布链接受 Raw 缓存影响，回读异常时可重试或回退。
3. 业务源在 [sources](sources)，每行一个规则。文件名前两位决定订阅编号。新跨组父子规则需明确审核 [覆盖表](tests/approved-overrides.txt)。脚本检查重复、空表、语法、缩量、跨组覆盖、关键命中、反例及生成结果。清单变化可以发现已撤下的规则，不对所有域名主动发起连通性探测。
4. [订阅校验清单](reports/manifest.json) 包含各文件 SHA-256、条数、预期绑定和下载链接。[语音版本](reports/voice.json) 记录官方快照时间。测试使用只读规则库，不访问用户数据库。CI 校验官网分发包和内含 Rules.db 的哈希，只取临时数据库，不安装程序，不上传二进制文件。

## 复现

在 anywhere-v5 目录使用 Python 3.11 或以上版本，无第三方依赖。

```sh
python3 -B -m unittest discover -s tests
python3 -B tools/build.py --check
python3 -B tools/check.py
temp_dir="$(mktemp -d)"
python3 -B tools/fetch_db.py "$temp_dir/Rules.db"
python3 -B tools/check.py --db "$temp_dir/Rules.db"
python3 -B tools/verify_links.py --db "$temp_dir/Rules.db"
```

不带 --db 时只用最小测试样本模拟内置规则。完整测试要求提供 --db，按「内置明确动作、自定义明确动作、默认动作、国家绕过」顺序检查，并分别模拟关闭和开启中国绕过。已知域名按后缀与关键词匹配，字面 IP 按最长前缀匹配。未匹配时假设开启防 DNS 泄漏，使用默认出口，不进行本地解析后的 IP 回退。检查结果为断言次数，包含多个维度对同一主机的检查。

维护时运行 `python3 -B tools/build.py` 生成，再执行上述测试。评审通过后再提交源码与生成物。回退客户端时停用 V5，恢复原来的 V4 订阅和绑定。仓库回退可对相应更新提交执行 git revert。

## 核对资料

[Anywhere 路由语义](https://github.com/NodePassProject/Anywhere/blob/main/Documentations/Routing.md) · [内核选择逻辑](https://github.com/NodePassProject/AnywhereKit/blob/d3a8f93ce8b19f08d6c20d8f8d34063d089c8c6a/Sources/AnywhereData/Services/ProxySelection.swift) · [阿里云 OSS](https://www.alibabacloud.com/help/en/oss/user-guide/regions-and-endpoints) · [腾讯云 COS](https://cloud.tencent.com/document/product/436/6224) · [微信云开发](https://docs.cloudbase.net/api-reference/webv3/quick-start/wechat-miniprogram) · [小程序联网域名](https://doc.dcloud.net.cn/uniCloud/publish.html) · [Cursor](https://cursor.com/docs/enterprise/network-configuration) · [Gemini](https://ai.google.dev/api)
