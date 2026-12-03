# OpenClaw `model-usage` 移植到小艺开放平台

本次选用 OpenClaw 自带的 `model-usage`。原包附有 Python 脚本，既能启动宿主的 CodexBar CLI 采集数据，也能离线处理导出 JSON。本次移植离线处理路径，保留 Codex／Claude、全部模型／代表模型／指定模型与最近 N 天筛选。选择这条路径可以用同一份 JSON 验证汇总逻辑，也可以在没有 CodexBar 的沙箱执行。[原始 Skill](https://github.com/openclaw/openclaw/blob/d79ab6195d8d0566b285008bcc30c01a6ce368e2/skills/model-usage/SKILL.md) · [原始 Python 脚本](https://github.com/openclaw/openclaw/blob/d79ab6195d8d0566b285008bcc30c01a6ce368e2/skills/model-usage/scripts/model_usage.py)

## 交付文件

- [小艺导入 ZIP](../personal-xiaoyi/packages/model-usage-xiaoyi.zip)，顶层目录为 `model-usage-xiaoyi/`。
- [平台 Skill 源码](platform/model-usage-xiaoyi/)，包括 `SKILL.md`、`module.json`、Python 脚本、合成 JSON 样例和上游 MIT 许可证。

源提交为 `d79ab6195d8d0566b285008bcc30c01a6ce368e2`。下载的原始 `SKILL.md` 和 `model_usage.py` 的 Git blob 分别为 `eca1c6dd6403c0cea5b2896eb2cb0f83280a2e79` 和 `ba6851735c9e3a7b0f7efa2ca9a18deddf895cb2`，与仓库的上游清单一致。[上游文件清单](../../../tools/skill-survey/data/bundled-tree.json)

## 修改与原因

| 文件 | 修改 | 原因 |
| --- | --- | --- |
| [`SKILL.md`](platform/model-usage-xiaoyi/SKILL.md) | 使用 `model-usage-xiaoyi` 作为技能名和目录名，改写中文触发描述，移除 `metadata.openclaw` 中的主机系统、`codexbar` 二进制门槛和 Homebrew 安装配置。 | 平台使用描述匹配任务，目录名须与 `name` 一致。离线统计只依赖可执行 Python 的沙箱。 |
| `SKILL.md` | 增加私有 CLI 的使用规则。用沙箱中的 `exec` 调用包内 Python 脚本，附件使用平台提供的路径，粘贴的 JSON 写入任务文件。平台会话固定消费 JSON 输出，并报告实际脚本错误。 | OpenClaw 的 `{baseDir}` 及宿主日志路径不能直接沿用。把数据放进文件可把待处理内容与命令分开。 |
| [`module.json`](platform/model-usage-xiaoyi/module.json) | 新增版本 `0.1.0` 和 `availableOn: ["cloudSandbox"]`。省略 `toolDependencies`。 | 平台 V6 要求用 `module.json` 提供版本。云端沙箱是本实验选择的目标运行环境。`exec` 是预置工具，Python CLI 随包交付，两者均无平台注册依赖。 |
| [`scripts/model_usage.py`](platform/model-usage-xiaoyi/scripts/model_usage.py) | 移除 `subprocess` 和 `run_codexbar_cost()`，要求显式传入 `--input`。保留文件、标准输入和原有的费用归并、排序、日期筛选、文本及 JSON 输出。 | 小艺任务只处理送入沙箱的导出数据。复用原算法使两端输出可直接比较。 |
| `scripts/model_usage.py` | 文件和标准输入均接受带 UTF-8 BOM 的 JSON。单对象显式声明的 `provider` 与参数不匹配时返回错误。 | 兼容带 BOM 的导出文件，并防止把一方的费用标为另一方。 |
| [`assets/sample-cost.json`](platform/model-usage-xiaoyi/assets/sample-cost.json) 与 [`LICENSE`](platform/model-usage-xiaoyi/LICENSE) | 添加合成用量样例，随包附上上游许可证。 | 样例支持无需账号数据的可重复联调，许可证保留上游授权和署名。 |

平台字段和私有工具声明按华为公开 V6 规范编写。`cloudSandbox` 是目标声明，能否在小艺 Claw 的目标配置中运行 Python CLI，需要平台调试记录确认。[华为 Skill 开发规范](https://developer.huawei.com/consumer/cn/doc/doccenter-celia/skill-development-standards-0000002592931546/)

## 本地验证

- 同一脚本输入下，Codex 和 Claude 的两种模式、标准输入指定模型、文本输出、最近一天过滤共 7 组 stdout 与上游脚本逐字节一致。移植代码通过上游原有的 12 项单元测试。
- 缺输入、JSON 格式错误、缺费用记录、供应方不匹配、数组中找不到指定供应方均有非零退出码。带 UTF-8 BOM 的文件和标准输入均可处理。
- 本地检查了名称、描述、版本、运行环境和 ZIP 文件完整性。解压 ZIP 后直接运行脚本，得到 `sample-orchid-7k2m` 为 `4.00 USD`，`sample-fern-8f3n` 为 `3.50 USD`。

进入解压后的 `model-usage-xiaoyi` 目录运行：

```powershell
python scripts/model_usage.py --input assets/sample-cost.json --provider codex --mode all --format json
```

## 小艺平台验证

2026 年 11 月 17 日，打开小艺开放平台时，当前浏览器进入华为账号登录页。导入解析、真机下发、`exec` 和 Python 沙箱调用均待联调。[小艺开放平台](https://developer.huawei.com/consumer/cn/hag/hagindex.html)

1. 登录后进入「Skill → 新建 Skill → 导入 Skill」，上传 ZIP，检查解读结果中是否保留 Python 脚本和样例文件。[华为导入指南](https://developer.huawei.com/consumer/cn/doc/service/import-skill-0000002592931542/)
2. 在小艺 Claw 的真机测试入口用个人测试组触发，发送「请用 `model-usage-xiaoyi` 运行内置样例，汇总所有 Codex 模型费用」。记录技能命中、实际 `exec` 命令、退出码和 stdout，核对 `4.00 USD` 和 `3.50 USD`。[华为真机测试指南](https://developer.huawei.com/consumer/cn/doc/service/skill-real-machine-testing-0000002592771628/)
3. 再用当前任务附件运行一次，确认 `--input` 能访问附件。用格式错误的 JSON 复测失败分支。仅看到金额文本时，脚本调度仍需用工具记录核实。
