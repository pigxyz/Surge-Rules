# Surge Rules

按服务分类的 Surge 匹配规则。见[规则目录与数量](lists/README.md)。列表不指定出口，分类仅用于匹配，不代表个人使用记录。

## 订阅

将以下示例放入配置的 `[Rule]` 段，替换示例策略名为已定义的策略。公开列表可直接读取，无需访问令牌。

```ini
RULE-SET,https://raw.githubusercontent.com/pigxyz/Surge-Rules/main/lists/AI.list,AI,update-interval=86400
```

其他分类可替换文件名和策略名。精确例外应放在宽泛规则之前。为避免父域覆盖专用下载、Copilot 等规则，建议按 Download、AI、Download-GitHub 的顺序引入。Download-Regional 可放在国内直连之后、FINAL 之前。

## 币安独立订阅

将 [Binance.list](lists/Binance.list) 放在 Crypto、通用代理及国内直连规则之前。示例中的 Crypto 需在本机定义。列表只提供匹配条件，出口由本机策略决定。币安规则已从 [Crypto.list](lists/Crypto.list) 移至 Binance.list。需要覆盖币安和其他交易所时，请同时订阅以下两份列表。构建时会检查两者是否共用上游或包含重复条目，发现冲突时停止发布。

```ini
RULE-SET,https://raw.githubusercontent.com/pigxyz/Surge-Rules/main/lists/Binance.list,Crypto,update-interval=86400,extended-matching
RULE-SET,https://raw.githubusercontent.com/pigxyz/Surge-Rules/main/lists/Crypto.list,Crypto,update-interval=86400,extended-matching
```

清单包含地区站点、静态资源、部分辅助服务和单个 IPv4 地址。云地址可能共享或重新分配。收录仅表示分流范围，不证明域名或地址归属。共享验证、统计和错误上报服务不按整站收录。对照来源包括 [elianokk](https://github.com/elianokk/ruleset/blob/main/Surge/Binance.list) 和 [zydou](https://github.com/zydou/domain-list-community-converter/blob/surge-rule-set/binance.txt)，本地补充保存在 src/Binance.list。

## 维护

编辑 `src/` 中的本地补充规则。运行 `python3 tools/build.py --refresh` 拉取 sources.json 里的公开上游，合并并去重，最后用 `python3 tools/build.py` 离线检查。需要 Python 3.9 以上和 curl。

GitHub Actions 在北京时间每天 03:27、主分支的输入文件变化或手动触发时运行。仅当所有检查通过且列表发生变化时，才提交 lists 目录。若 Actions 写权限受限，请查看任务日志。上游失败、规则格式异常、精确冲突或大幅变更时保留上一版，检查差异后再处理。域名父子关系和应用行为还需在 Surge 验证。

## 上游

- [forecho/broker-rules](https://github.com/forecho/broker-rules) 的 Broker.list，按 AGPL-3.0 保留上游许可。见 licenses/forecho.txt。
- [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 的 Claude、Anthropic、Gemini、Binance 和 OKX 列表，按 GPL-2.0 保留上游许可。见 licenses/blackmatrix7.txt。上游归档后自动检查可能没有变化。

合并时过滤部分共享域名和宽泛关键词，分开银行与券商规则。来源地址见 sources.json，改动见构建脚本和 Git 历史。域名命中不代表网站可信或账户已验证。
