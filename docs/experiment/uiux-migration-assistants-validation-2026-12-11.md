# UI/UX Skill 整包迁移与手动版对照验证

验证记录始于 2026 年 12 月 11 日，归档于 12 月 12 日。结论：本地“固定原始源码包 → 诊断 → 代码适配 → 实际打包 → 原版/手动版对照”已通过。验证发现导入兼容、资源保护和 JSON 编码问题，两个辅助 Skill 已据此更新至 0.3.1。系统小艺中的模型调用、PC/云沙箱委托、平台导入及上架尚未验证。

## 1. 验证对象与来源

本次选择 UI/UX Pro Max，覆盖手动版的领域检索、技术栈检索、设计系统生成，以及 MASTER 和页面覆盖文件的内容交付。迁移候选名称为 ui-ux-pro-max-rebuilt，最终版本 0.1.1，使用独立名称和目录，不覆盖原手动版本。

| 对象 | 固定依据 | 来源边界 |
| --- | --- | --- |
| 原始运行包 | Next Level Builder 上游提交 b2a05eceeb45e3568bb9c60d1af699cdff6791bd；29 份文件均按上游 Git blob 核验 | 从固定提交的 src 脚本、data、原 SKILL.md 和 LICENSE 组装；没有取得当年下载的 ClawHub ZIP 原件 |
| 手动成功版 | 项目归档 ui-ux-pro-max-xiaoyi-0.2.0.zip，32 个运行文件 | 与现有手动版目录的 32 个文件逐字节一致；上架状态来自作者确认，线上包同一性未独立核验 |
| 重建候选 | 通过辅助工具从原始运行包创建独立 job，保留源快照，实际写入适配代码并生成 ZIP | 新入口由 Codex 根据源 API 和对照契约编写，没有复制手动成品入口或以重打包冒充适配 |

上游：[固定提交](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/b2a05eceeb45e3568bb9c60d1af699cdff6791bd)。本地[来源及逐文件清单](../../code/ports/ui-ux-pro-max/source-upstream/source-manifest.json)、[手动移植记录](../../code/ports/ui-ux-pro-max/port-record.md)可复查对应关系。

| 产物 | SHA-256 |
| --- | --- |
| 组装的原始 ZIP | 174764dcdc5732e41b66c8d9c7408794aba356ef8b7d08117e3052eeafa68c35 |
| 手动 0.2.0 ZIP | a8da9c0c16802e8fd2cf14f5e2c2cc4e4d687ab914d1fd134a907c77e824cd29 |
| 重建 0.1.1 ZIP | bd2afe1bd28c8b5a0c126c0d11e2ad70555ecec057933918c0fa789c75e0b3a7 |

## 2. 如何使用两个辅助 Skill

本轮由 Codex 按两个辅助 Skill 的指令进行本地编排，调用从其固定 ZIP 解出的真实 migration_tools.py。请求和回复逐次落盘，保存工具版本与脚本哈希。这里没有运行小艺模型，也没有模拟平台成功界面。

诊断助手实际执行 probe_runtime 和 inspect_package，取得原 ZIP 的文件、哈希、Python AST 导入与函数清单。结合源代码确认：业务依赖 Python 标准库、同目录模块和 24 份 CSV；核心算法可保留，需要补充平台入口、配置、导出协议和加载兼容。

改写助手的工具依次执行 start_migration、put_file、set_plan、validate_candidate、build_candidate；修订轮增加 adapt_local_imports 和 diff_file。源文件保存在不可变 source，改动只落到 candidate。诊断文件、每次 JSON 请求、实际输出、源快照、初稿与最终包均留在本轮 session。

生成物保留原 BM25 核心及全部数据，新增两个结构化函数 search_design、design_system，返回算法结果、格式化文本和文件内容映射。CLI 和设计业务保留，只调整必要的本地导入。平台参数与失败约定写入新 SKILL.md 和 module.json。

## 3. 实际失败与修改

### 3.1 语法和包结构通过，运行导入仍失败

首稿可打包，但包加载下的检索和带页面导出的两个冒烟用例都报 No module named 'core'。原因是原模块采用直接脚本的本地导入，新增平台入口却可能以包或独立文件方式加载。

修订新增通用 adapt_local_imports：识别同目录 from 导入，覆盖顶层及函数内部，生成按 __package__ 分支的导入；重复执行不再次包装。新入口还按自身目录创建独立包命名空间，避免依赖宿主当前目录或已有 core 模块。

对手动版的附加边界测试发现，当前本地独立文件加载和直接路径页面导出也会遇到导入错误。这只说明所测加载方式下的行为，不据此断言作者已上架版本在其目标执行器中不可用。

### 3.2 必保资源原先没有强制保护

原检查器验证语法和元数据，没有强制保证迁移计划要求保留的数据仍完整。设计生成器在缺数据时可能给出默认值，因此仅看到设计结果不足以证明资料已正确读取。

set_plan 增加 preservePaths。UI/UX 声明 data/ 与 scripts/core.py 保持原始字节，许可另有独立保护。删除 ui-reasoning.csv 后，候选检查器拒绝通过；新入口执行时也明确报缺资源。恢复后重新打包，ZIP 哈希与原最终包一致。

### 3.3 Unicode 测试通信失败

一轮对照只有 63/93 项成功，失败均表现为原版、手动版及候选的 Unicode 输出在本机默认 GBK 通道中编码或解析失败。该轮结果完整保留为 round-2-encoding-failure.json，没有改业务断言使其变成通过。

测试探针和辅助工具 CLI 的 JSON 输出改为 ASCII 转义，解析后保留原 Unicode 字符。另增加强制 GBK 通道下的中文、勾号和 emoji 往返测试。原 CLI 对照统一使用 Python UTF-8 模式，三个版本采用相同条件。没有为解决编码而删除或替换业务输出字符。

## 4. 最终本地结果

| 验证 | 数量与判定 | 实际结果 |
| --- | --- | --- |
| 领域检索 | 10 个 domain | 与原版及手动版结果一致 |
| 技术栈检索 | 13 个 stack | 与原版及手动版结果一致 |
| 自动领域选择 | 3 组输入，含一组中文关键词 | 同算法结果一致；不构成小艺模型翻译效果验证 |
| 设计与导出内容 | 5 组输入，含 Markdown、ASCII、MASTER、页面覆盖 | 完整结构、文本和文件内容映射一致 |
| 三种加载方式 | 上述 31 组输入分别在包、直接路径、独立文件加载下运行 | 93/93 项与上游和手动版对照一致；不是 93 个独立业务场景 |
| 非法输入 | 12 项，含缺查询、错误选择器、布尔计数、错误导出类型和页面参数 | 12/12 明确拒绝 |
| 保留原 CLI | 领域 JSON、技术栈 JSON、设计 Markdown 三项 | 原版、手动版和候选退出码及 stdout 一致 |
| 本地文件交付 | MASTER.md 和 overview.md | 两份均实际保存并回读一致；平台文件交付未测 |
| 源内容保持 | 24 个 CSV、core.py、LICENSE | 26/26 逐字节不变 |
| 缺资源与恢复 | 删除数据、检查、执行、恢复并重建 | 检查拒绝，运行报错，恢复后哈希相同 |
| 辅助工具测试 | 30 项打包、路径、改写、导入、资源及编码测试 | 30 项通过；两个辅助 Skill 的基础校验通过 |

所有版本的导出时钟在本地测试统一固定为 2026-12-11 12:00:00，以比较完整文件内容，而非丢弃时间字段。此验证不是性能试验，也不推断所有输入的语义等价。

## 5. 可支持的结论与未完成项

本地证据支持：两个辅助 Skill 的工具接口可以在 Codex 编排下处理真实多文件 Python 技能，保留数据与核心算法，写入适配代码，生成实际候选，并通过所列对照。新增改进适用于同类本地导入、资源保持和编码问题，不依赖硬编码复制 UI/UX 手动成品。

还不能据此宣称：系统小艺的模型已正确选择并使用两个助手、平台已提供可达的 Python 委托环境、新包已导入或上架，以及所有手动成功案例均已自动覆盖。系统小艺的真实加载、参数、执行、文件交付和回传仍需在登录平台后单独验证。

若要求证明与当时 ClawHub 原包完全同一，还需取得该历史 ZIP 并核对本次固定上游源包的差异。当前已经核对可复用的 24 个 CSV、core.py 和 LICENSE 与手动版相同，未补造未知的历史版本号。

## 6. 复查与产物

- [最终重建 UI/UX ZIP](../../output/migration-assistants/uiux-validation/ui-ux-pro-max-rebuilt-0.1.1.zip)
- [实际回归结果 JSON](../../output/migration-assistants/uiux-validation/uiux-regression.json)
- [原始源码组装包](../../output/migration-assistants/uiux-validation/ui-ux-pro-max-upstream-b2a05ec.zip)、[产物审计](../../output/migration-assistants/uiux-validation/artifact-audit.json)：确认两个最终发布包的 helper 字节与实际执行过的 helper 相同，手动版 32 文件与归档一致。
- [编码失败原记录](../../output/migration-assistants/uiux-validation/round-2-encoding-failure.json)
- [本轮 session 定位](../../output/migration-assistants/uiux-validation/latest.json)：其中保存 operations.jsonl、requests、responses、源及候选、初稿和最终包、全部结果和导出文件。
- [诊断助手 0.3.1](../../output/migration-assistants/skill-migration-diagnose-0.3.1.zip)、[改写助手 0.3.1](../../output/migration-assistants/xiaoyi-skill-adapter-0.3.1.zip)
- [验证脚本](../../code/ports/migration-assistants/regression_uiux.py)、[生成入口和探针](../../code/ports/migration-assistants/uiux_validation/)

本地复现顺序：运行 regression_uiux.py prepare，保留初次失败；运行 build.py 生成最新工具包，再运行 repair 和 compare。prepare 固定使用历史 0.2.0 工具包作为首稿，repair 使用 0.3.1，所有实际请求可审阅。系统小艺验证按[操作手册](../../code/ports/migration-assistants/tests/manual.md)另行执行。
