# Surge Rules

按业务管理 Surge 规则。策略、节点、DNS 和设备配置由本机管理，仓库只提供匹配条件。

| 规则集 | 内容 | 建议策略 |
| --- | --- | --- |
| Download | 软件、模型、生成视频 | Download |
| AI | 对话、开发、模型 API | AI |
| Download-GitHub | GitHub 通用下载，放在 AI 之后 | Download |
| Finance-US | 美国银行与信用卡 | Finance |
| FinTech | 支付、钱包、汇款平台 | Finance |
| Finance-HK | 香港银行候选规则，默认不接入 | 由本机选定 |
| Broker | 券商、交易及行情 | Broker |
| Crypto | 数字资产平台 | Crypto |
| WiFi-Calling | 运营商网关及通话网段 | Wi-Fi Calling |
| Direct-CN | 国内服务选集 | DIRECT |
| Download-Regional | 软件更新、游戏、软件包及镜像 | 国内直连之后使用 Download |

## 维护

编辑 `src/` 中的本地补充规则。运行 `python3 tools/build.py --refresh` 拉取 sources.json 里的公开上游，合并并去重，最后用 `python3 tools/build.py` 离线检查。需要 Python 3.9 以上和 curl。

GitHub Actions 在北京时间每天 03:27、主分支的输入文件变化或手动触发时运行。仅当所有检查通过且列表发生变化时，才提交 lists 目录。若 Actions 写权限受限，请查看任务日志。上游失败、规则格式异常、精确冲突或大幅变更时保留上一版，检查差异后再处理。域名父子关系和应用行为还需在 Surge 验证。

## 接入顺序

私有仓库需要先经认证同步到本地。不要将访问令牌写入订阅 URL 或配置文件。列表安装到配置旁的 lists 目录后，可按下面的形式引用。

```ini
RULE-SET,lists/Finance-US.list,Finance,extended-matching
RULE-SET,lists/FinTech.list,Finance,extended-matching
RULE-SET,lists/Broker.list,Broker,extended-matching
```

先保留本机的精确例外。Copilot 和视频下载等专属规则优先于 GitHub、OpenAI 等父域。请按 Download、AI、Download-GitHub 的顺序加载，防止父域抢先匹配。苹果智能、Steam、通用媒体、共享地址和设备专用规则继续由本机配置管理。Download-Regional 放在国内直连和局域网保护之后、FINAL 之前。Wi-Fi Calling 另需本机 DNS 配置。

## 上游

- [forecho/broker-rules](https://github.com/forecho/broker-rules) 的 Broker.list，按 AGPL-3.0 保留上游许可。见 licenses/forecho.txt。
- [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 的 Claude、Anthropic、Gemini、Binance 和 OKX 列表，按 GPL-2.0 保留上游许可。见 licenses/blackmatrix7.txt。上游归档后自动检查可能没有变化。

合并时过滤部分共享域名和宽泛关键词，分开银行与券商规则。来源地址见 sources.json，改动见构建脚本和 Git 历史。域名命中不代表网站可信或账户已验证。
