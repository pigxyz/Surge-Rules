# Surge Rules

按服务分类的 Surge 匹配规则。见[规则目录与数量](lists/README.md)。列表不指定出口，分类仅用于匹配，不代表个人使用记录。

## 订阅

将以下示例放入配置的 `[Rule]` 段，替换示例策略名为已定义的策略。公开列表可直接读取，无需访问令牌。

```ini
RULE-SET,https://raw.githubusercontent.com/pigxyz/Surge-Rules/main/lists/AI.list,AI,update-interval=86400
```

其他分类可替换文件名和策略名。精确例外应放在宽泛规则之前。为避免父域覆盖专用下载、Copilot 等规则，建议按 Download、AI、Download-GitHub 的顺序引入。Download-Regional 可放在国内直连之后、FINAL 之前。

## 币安独立订阅

将 [Binance.list](lists/Binance.list) 放在 Crypto、通用代理及国内直连规则之前。示例使用内置 DIRECT，按需替换。列表只提供匹配条件，出口由本机策略决定。币安规则已从 [Crypto.list](lists/Crypto.list) 移至 Binance.list。需要覆盖币安和其他交易所时，请同时订阅以下两份列表。构建时会检查两者是否共用上游或包含重复条目，发现冲突时停止发布。

```ini
RULE-SET,https://raw.githubusercontent.com/pigxyz/Surge-Rules/main/lists/Binance.list,DIRECT,update-interval=86400,extended-matching
RULE-SET,https://raw.githubusercontent.com/pigxyz/Surge-Rules/main/lists/Crypto.list,DIRECT,update-interval=86400,extended-matching
```

清单包含地区站点、静态资源、部分辅助服务和单个 IPv4 地址。云地址可能共享或重新分配。收录仅表示分流范围，不证明域名或地址归属。共享验证、统计和错误上报服务不按整站收录。对照来源包括 [elianokk](https://github.com/elianokk/ruleset/blob/main/Surge/Binance.list) 和 [zydou](https://github.com/zydou/domain-list-community-converter/blob/surge-rule-set/binance.txt)，本地补充保存在 src/Binance.list。

## 维护

编辑 `src/` 中的本地补充规则。运行 `python3 tools/build.py --refresh` 拉取 sources.json 里的公开上游，合并并去重，最后用 `python3 tools/build.py` 离线检查。需要 Python 3.9 以上和 curl。

GitHub Actions 在北京时间每天 03:27、主分支的输入文件变化或手动触发时运行。仅当所有检查通过且列表发生变化时，才提交 lists 目录。若 Actions 写权限受限，请查看任务日志。上游失败、规则格式异常、精确冲突或大幅变更时保留上一版，检查差异后再处理。域名父子关系和应用行为还需在 Surge 验证。

## 上游

- [forecho/broker-rules](https://github.com/forecho/broker-rules) 的 Broker.list，按 AGPL-3.0 保留上游许可。见 licenses/forecho.txt。
- [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 仅作为历史条目的来源说明，保留 licenses/blackmatrix7.txt。自动构建已停止访问该项目。

合并时过滤部分共享域名和宽泛关键词，分开银行与券商规则。来源地址见 sources.json，改动见构建脚本和 Git 历史。域名命中不代表网站可信或账户已验证。

## 按服务订阅

| 服务 | 列表 | 匹配范围 |
|---|---|---|
| Google | [Google.list](lists/Google.list) | Google 服务域名与审核过的 IPv4 前缀 |
| GitHub | [Download-GitHub.list](lists/Download-GitHub.list) | 网站、Git、API、Pages、Packages 及下载附件 |
| X | [Twitter.list](lists/Twitter.list) | x.com、Twitter、媒体域名和网络地址 |
| Dropbox | [Dropbox.list](lists/Dropbox.list) | 文件同步、静态资源、共享文件及关联产品 |
| LINE | [LINE.list](lists/LINE.list) | LINE 应用、CDN 和服务网络 |

建议先匹配既有的直连例外、AI、YouTube 和 X 媒体等专用规则，再引入相关综合列表。GitHub Copilot 的专用域名在 AI.list 中，npm 的主域名在 Download.list 中。IP 规则带 no-resolve，只在有地址可供判断时匹配。列表不包含 IPv6，按需单独处理。

- [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat/tree/meta/geo/geosite/classical) 提供五类域名数据。转换、去重、过滤共享后缀和跨组冲突的逻辑在 [tools/services.py](tools/services.py)。生成的对应服务规则按 [GPL-3.0](licenses/MetaCubeX.txt) 保留来源和许可。Google 媒体正则由父域覆盖，GitHub 构建产物主机按编号 0 到 19 展开。
- [GitHub Meta](https://api.github.com/meta) 提供网站、Git、API、Pages 和 Packages 的 IPv4 范围，构建时刷新。避免收录 Actions 运行器和整个云平台。Copilot 与其他服务可能共用网络，优先使用域名分流。
- Google 的审核范围交叉核对 [goog.json](https://www.gstatic.com/ipranges/goog.json)、[cloud.json](https://www.gstatic.com/ipranges/cloud.json) 和公开路由。每次构建重新检查已选前缀，不包含公共 DNS 网段。其他静态 IPv4 数据根据 [RIPEstat](https://stat.ripe.net/) 对照 AS13414、AS35995、AS63179、AS19679、AS38631 的公告，由维护者复核后更新 src。名单不能证明单个 IP 上只有一个服务。
- 保留已使用的服务域名，参考 [Dropbox 官方域名](https://help.dropbox.com/security/official-domains) 和 [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) 历史清单。未采用覆盖其他平台的宽泛关键词。使用 `python3 tools/check_services.py` 可单独复核服务边界。


## 服务分类与维护范围

- [sources.json](sources.json) 记录即时通讯、社交、媒体、游戏平台、Apple、交易所与 AI 服务的来源。按 [MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat) 分类读取，转换规则见 [tools/routes.py](tools/routes.py)，许可证见 [licenses/MetaCubeX.txt](licenses/MetaCubeX.txt)。Truth Social 与咪咕从分类合集按明确的服务域名筛选，不会引入整个合集。
- ChatGPT 语音按 [OpenAI 公布的地址](https://openai.com/chatgpt-voice.json) 更新具体 IPv4 地址。Telegram 参考 [服务商的 CIDR 文件](https://core.telegram.org/resources/cidr.txt)，Facebook 交叉核对公开网络公告。Steam、Apple 等已有网段保留在 src 中，新增地址需复核。兼容性检查涵盖 [Apple 企业网络文档](https://support.apple.com/en-us/101555) 和 [OpenAI 网络说明](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)。共享云平台不按整个后缀或运营商地址池收录。
- Finance-HK 包含香港及澳门地区的银行和支付域名，与 Finance-US、FinTech、Broker、WiFi-Calling 分开。香港银行参考 [HKBank](https://github.com/pigxyz/bank-rules/blob/main/rule/Surge/HKBank.list)。同一机构不同国家或业务可能共用域名。
- 建议先匹配专用站点，再匹配宽泛列表。Binance 与 Crypto 在 GitHub 之前，Download、AI 在 Download-GitHub 之前，Instagram 在 Facebook 之前，YouTube 在 Google 之前。Apple 智能与专用代理可在 Apple_All_No_Resolve 之前单独处理。LinkedIn 包括登录、短链接、地区站点、静态资源及内容分发主机。
- 构建会核对重要主机、禁止未审核的广域规则、检查新增地址格式与大幅增减。构建失败时自动发布流程不会提交新列表。清单不保证某个网站或账户的可用性。
