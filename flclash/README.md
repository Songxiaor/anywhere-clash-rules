# FlClash 分流模板

按 App 分组的分流配置，**不含任何节点**，填入自己的机场订阅就能用。

## 怎么用

1. 下载 [template.yaml](https://raw.githubusercontent.com/Songxiaor/anywhere-clash-rules/main/flclash/template.yaml)（右键 → 链接存储为）。
2. 用文本编辑器打开，把「在这里粘贴你的机场订阅链接」换成你自己的订阅链接，保存。
3. 在 FlClash 的「配置」页添加这个文件，选中它，再到「代理」页选线路。

订阅链接等于账号密码，填好之后的文件不要再发给别人。

## 要知道的

| 情况 | 说明 |
| --- | --- |
| 规则更新 | `rules/` 里的规则每天自动更新，不用重新导入 |
| 策略组更新 | 需要重新下载模板 |
| 机场没有某个国家的节点 | 那个国家的组是空的，不要选它（选了会变成直连） |
| Claude / ChatGPT | 默认走美国节点，可以在各自的组里改 |

## 规则文件

| 文件 | 内容 |
| --- | --- |
| [AppleDownload.list](rules/AppleDownload.list) | Apple 下载（13 条） |
| [ChatGPT.list](rules/ChatGPT.list) | ChatGPT（23 条） |
| [Claude.list](rules/Claude.list) | Claude（43 条） |
| [CnApp.list](rules/CnApp.list) | 国内应用（297 条） |
| [CnAppAd.list](rules/CnAppAd.list) | 国内 App 去广告（82 条） |
| [FastBrowse.list](rules/FastBrowse.list) | 高频极速浏览（46 条） |
| [Gemini.list](rules/Gemini.list) | Gemini（48 条） |
| [Google.list](rules/Google.list) | Google（12 条） |
| [Grok.list](rules/Grok.list) | Grok（4 条） |
| [LargeDownload.list](rules/LargeDownload.list) | 大文件下载（37 条） |
| [OverseasDev.list](rules/OverseasDev.list) | 海外开发与工具（24 条） |
| [OverseasSocial.list](rules/OverseasSocial.list) | 海外通讯社交（83 条） |
| [Speedtest.list](rules/Speedtest.list) | 测速网站（16 条） |
| [TRAE.list](rules/TRAE.list) | TRAE（23 条） |
