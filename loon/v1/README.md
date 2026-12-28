# Loon v1 分流订阅

[自动更新与检查](https://github.com/Songxiaor/anywhere-clash-rules/actions/workflows/loon-v1.yml) · [有序远程规则](templates/remote-rule.conf) · [公开本地保护](templates/local-rule.conf) · [自有清单](reports/manifest.json) · [上游锁](config/external.json)

本目录只提供分流片段。使用前需要对应策略组。不要作为完整配置导入，也不要把两份本地保护叠加。模板不含节点、DNS 插件、证书或密钥。

## 顺序和保护

1. 保留一份本地 [Rule]，其中包含微信进程、IPv6 守卫、微信 DNS 两条例外、局域网、支付和 UDP 保护。微信进程直连优先。IPv6 按中国直连、其他拒绝处理，最终兜底为家宽出口。
2. [Remote Rule] 按模板行序加载。第三方 HTTPDNS 和广告拒绝先于业务分组，自有拒绝与细分服务按优先级排列，第三方业务在通用 cn 和 GEOIP 之前。不能把同策略不同批次合并。Steam 登录、商店、下载、国内资源分别走身份认证、海外开发、大流量下载、直连。境外 COS 显式端点走家宽。加密货币平台保留拒绝。
3. 公开模板仅为 545 个已核对的精确域名放行 UDP、QUIC 和 STUN，其他子域不会自动继承。4 个 TRAE 子域显式拒绝这些协议。会影响依赖子域的通话、设备和视频。需要原有国内后缀例外时，用下面的私有构建替代公开本地保护。完整版本先在本机生成拒绝保护，再开放国内后缀，避免绕过第三方拦截。两种版本均保留协议默认拒绝。

## 来源和更新

自有规则来自同仓库 anywhere-v5 的 12 组产物、flclash/rules 的五份规则和 inline 下裁剪的规则输入。第三方由 [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) 原站提供，使用其 Clash 文本的兼容规则子集，直接引用固定提交。请查阅[上游说明](https://github.com/blackmatrix7/ios_rule_script#特别声明)和[许可](https://github.com/blackmatrix7/ios_rule_script/blob/master/LICENSE)。构建临时下载用于比对，不发布第三方原始列表或完整保护文件。清单中的总条目数包含来源间重复项。

每日北京时间 06:17、同仓 Anywhere V5 主分支成功运行后和手动触发时，工作流检查上游，验证通过后只提交变更的生成物。推送和 PR 做只读检查。上游不可用、摘要错误、源规则异常、敏感类型变化、拒绝删除、跨策略冲突摘要变化、订阅结构变化或本地保护变化会阻断相应自动更新，需人工复核。发布后再下载全部 URL 核对状态、行数及 SHA-256。发布后网络检查失败会标红，不能自动撤回已发布的提交。

自有列表使用 main 的稳定地址。第三方有内容变更且通过检查时，工作流更新模板中的固定提交 URL，已复制到客户端的旧地址不会自行改写。同步新模板时需重新生成配套的私有本地保护。客户端实际远程解析、进程匹配、GEOIP 和流量行为需另行验证。

## 本地检查

在完整仓库的 loon/v1 下运行，Python 3.11+，仅标准库。下面命令不操作客户端。

```sh
python3 -B -m unittest discover -s tests -v
python3 -B tools/release.py --private
python3 -B tools/verify_links.py .
```

私有输出为 private/local-rule.conf，默认被 Git 忽略。维护者可用已认证 gh 和 python3 -B tools/release.py --refresh --write 生成候选。策略例外由 config/overrides.json 维护，测试见 tests/expected.json。受保护的变更需要在隔离副本中审阅冲突、测试和清单，不能仅为通过检查而替换摘要。回滚时暂停定时发布，恢复上一已验证提交的输入、模板和清单，核验全部链接后再启用更新。
