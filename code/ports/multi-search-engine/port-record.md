# multi-search-engine 移植记录

移植尝试者：王师师（小艺适配与验证）。记录日期：2026-12-03。状态：部分入口可用，未上架。

| 对照项 | 移植前 | 小艺适配后 |
|---|---|---|
| 功能与运行方式 | 原任务要求按指定引擎检索并比较各引擎返回的结果；原包提交号待核。 | 将 16 个入口模板、参数与操作规程拆开，用 web_fetch 逐个读取；补充搜索单列来源。 |

[小艺规程](platform/multi-search-engine/SKILL.md) · [引擎配置](platform/multi-search-engine/references/engines.md)

## 修改、结果与困难

把 16 个引擎的查询模板与特殊参数集中放入 `references/engines.md`。小艺按任务选择引擎，对关键词做一次 UTF-8 URL 编码，再用内置 `web_fetch` 顺序读取结果。跨引擎合并时按页面去重并保留来源。规程区分有结果、无结果和不可读，遇到不可读页面时返回查询链接；使用 `web_search` 补充时单列“小艺联网搜索”。

**结果。** 作者在 OpenClaw 中用「鸿蒙系统」实测 16 个配置入口中的 14 个。仅 Bing CN 和 Bing INT 返回完整列表，360 和搜狗返回部分摘要，其余 10 个已测入口未取得可用结果。可用引擎过少，暂未上架。[逐入口测试与问题记录](issues.md) · [引擎表](platform/multi-search-engine/references/engines.md) · [小艺包](../personal-xiaoyi/packages/multi-search-engine-xiaoyi-2.2.0.zip)
