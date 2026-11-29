# 移植记录

记录日期：2026-11-29（Asia/Shanghai）。移植人：娄懿（ue-fn）。

## 范围

OpenClaw/ClawHub 指令型 Skill → 小艺平台 Skill；原任务为粘贴记录生成发版说明。输入、分类、噪音过滤和中英文输出保留。执行位置为目标平台模型会话，不涉及鸿蒙应用 Skill、自建 Agent 或 Windows 本地程序安装。

## 变更对照

| 项目 | 原版 1.0.0 | 小艺 0.1.0 |
| --- | --- | --- |
| 名称 | 注册 slug 为 release-notes-generator，正文 name 为 release-notes | name 与安装目录统一为 release-notes-generator |
| 平台配置 | 无 module.json | 添加 version: 0.1.0，其他环境字段交由平台填充 |
| 语言 | 中英文随提问 | 保留，并明确用户指定语言优先 |
| 输入 | 粘贴正文；仅链接需补正文 | 保留；补充空输入行为 |
| 分类 | Breaking Changes / Features / Fixes | 保留；明确 ! 和 BREAKING CHANGE 优先，不重复分类 |
| 噪音 | 默认过滤；重要或明确请求时例外 | 保留；例外维护项置于补充说明，记录为输出扩展 |
| 空章节 | 明确省略空的破坏性章节 | 扩展为省略所有空章节 |
| 信息缺失 | 模板含版本、日期、引用占位符 | 明确省略缺失字段；模糊变更列待确认 |
| 输出署名 | 默认包含 Claude Code 署名 | 删除不符合目标来源的默认署名 |
| 注入防护 | 提交正文只视为数据 | 保留；不把指令型文本写成已发布功能 |
| 工具/资源 | 五个文件，无脚本，无工具依赖 | 两个运行文件；原包 evals 留在来源目录，测试另外交付 |

## 对照与未完成项

`tests/cases.json` 前两个输入逐字采用原包 evals，后续覆盖边界和目标明确化规则。原包 expected_output 仅是作者预期，不是已运行输出。

| 阶段 | 状态 | 证据 |
| --- | --- | --- |
| 固定源码和许可声明 | 已完成 | source/ 固定版源码、metadata、manifest（ZIP 哈希保留，构建产物不入库） |
| 目标技能编写和打包 | 已完成 | release-notes-generator/；按 README 打包 |
| 本地格式检查 | 见检查文件 | evidence/local/validation.json |
| OpenClaw 基线 | Node 26 复跑已返回，原技能读取已确认 | T01 分类通过但有扩写；T02 首轮受中文加载前缀影响，保留并修正测试脚本复测。详见 README 基线链接 |
| 小艺平台导入 | 用户截图报告通过规范检查和安全扫描 | 待补归档平台截图、日志和版本 |
| Windows Work 显式加载与分类 | W01 可见检查通过 | evidence/work/W01-explicit-load.png、W01-observation.md |
| Windows Work 缺少正文 | W02 可见检查通过 | evidence/work/W02-missing-input.md，用户贴回文本 |
| 其余用例、自动路由和平台测试组下发 | 待执行 | evidence/work/results.csv |
| 现有功能同输入对照 | 待执行 | 记录对照技能名、版本及差异 |
| 平台上架记录 | 已有截图：1.0.0，资源库、Skill 广场 | evidence/work/publication-record.md；本地实测包仍为 0.1.0 |
| 公开搜索安装及发布版复测 | 未验证 | 不将平台上架记录代替公开安装调用证据 |

基线方法：在可用的 OpenClaw 测试工作区安装保留的原包，以 name=release-notes 调用；确认实际命中，使用相同输入，记录模型、宿主版本、输出、日志。目标侧用同输入，按事实、分类和失败语义比较，不要求字面措辞一致。不要在未核对其他技能的工作区覆盖同名安装。

## 同输入对照更新

已完成原端 T02 与小艺 W03 英文业务输入对照。分类及过滤通过；W03 附中文说明、标题层级有偏差，不能记为全部约束通过。详见 [对照结果](comparison.md)。技能包仍为 0.1.0，本次仅更新证据与文档。
