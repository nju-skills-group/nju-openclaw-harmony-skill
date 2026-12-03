# ui-ux-pro-max 移植记录

移植尝试者：王师师（小艺适配与验证）。记录日期：2026-12-03。状态：已上架（移植者确认）。

| 对照项 | 移植前 | 小艺适配后 |
|---|---|---|
| 功能与运行方式 | 原版 CLI 以关键词、领域或技术栈检索设计资料，并生成设计系统。 | 小艺将中文需求组织为检索参数，经两个函数复用原算法；导出内容由平台写入。 |

[上游项目](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) · [平台入口](platform/ui-ux-pro-max/scripts/xiaoyi.py) · [随包数据](platform/ui-ux-pro-max/data/)

## 修改、结果与困难

原版通过 CLI 检索设计资料、生成设计系统。移植时保留 BM25 检索、设计规则、领域与技术栈 CSV，在 `scripts/xiaoyi.py` 增加小艺可调用的 `search_design` 和 `design_system`。前者校验关键词、领域、技术栈与结果数，后者返回结构化设计系统、格式化文本和待导出的文件内容。

中文请求可转成英文关键词检索，再用中文交付结果。导出时由脚本生成 `design-system/MASTER.md` 和页面覆盖文件的内容，在用户要求保存且工作区可写时交给平台写入。脚本不可用时，规程允许直接读取相关 CSV，并说明实际采用的路径。

**结果。** 作者确认已上架，可作为期末展示的个人成果。课程演示可选“为课程作业看板生成设计系统，并给出任务列表页规则”，展示检索依据及页面输出。本次归档尚缺上架页链接或截图、对应线上版本和演示记录。[源码与规程](platform/ui-ux-pro-max/) · [小艺包](../personal-xiaoyi/packages/ui-ux-pro-max-xiaoyi-0.2.0.zip)
