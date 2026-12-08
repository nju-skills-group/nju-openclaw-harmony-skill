# OpenClaw Skill 向 HarmonyOS 迁移研究——丙组最终研究总结报告

**日期：2026 年 12 月 4 日**
**南京大学软件工程学习小组 · 丙组**
**状态：结项提交审阅版；研究工作已收尾，最终审阅记录待成员确认。**

## 摘要

本研究面向 OpenClaw Skill 向 HarmonyOS 生态迁移的问题，考察现有技能编译、适配和运行优化技术能够承担的工作，以及实现完整功能所需要的外部条件。丙组通过文献阅读、固定版本源码分析、九个代表样本的静态适用性评估，形成三方案技术机制对比表、SkillVM 路线覆盖能力评估 V2 和 SkillIR v0 规范草案，并建立采用 MIT 许可的公开发布仓库、贡献规范、文件级导入工具及自动化测试。

研究表明，统一表示、能力差距分析、指令适配和运行接口设计能够辅助迁移，但不能替代目标平台缺失的模型、业务工具、专用运行时和授权能力。当前研究不宣称已实现完整 VM、自动生成器、真实鸿蒙覆盖率或性能提升。具体 Skill 移植和发布按丙组最新决定作为可选延伸工作，不阻塞研究结项。

## 1. 研究背景与目标

OpenClaw Skill 由自然语言说明、结构化元数据及可选脚本和资源组成。其实际行为依赖模型、Agent 框架、工具、授权与操作系统环境。鸿蒙应用 Skill、小艺平台 Skill、自建 Agent 的调用方式不同，复制源文件不意味着完成迁移。

丙组负责现有 SkillVM 技术的比较与适用性研究，设计平台无关的 SkillIR，并建立开源发布基础设施，而非从零开发 VM。原计划的首个及首批五个正式 Skill（L1×3、L2×2）尚未完成；依据本轮组内安排，实际移植和发布不再作为研究结项的必需条件。

## 2. 文献阅读与复现情况

研究仓库中可核实的独立论文阅读笔记共六篇；另在 C1 中集中研究 SkCC 和 SkillSmith。因此下表涉及八项研究，不等同于八份独立精读笔记，也不证明所有成员均完成原定个人阅读任务。

| 研究 | 核心内容 | 对项目的启发 |
| --- | --- | --- |
| Gorilla | API 检索、选择和调用 | 工具名称、参数约定与真实调用能力应分开 |
| Skill VM | 能力画像、差距适配、环境准备及反馈优化 | 按目标模型、框架和宿主差异研究迁移 |
| SkillGuard | 权限声明及运行时强制 | Skill 指令不能自行授予执行权限 |
| Harnessing Agent Skills | 技能参与运行的架构与治理 | 区分静态文件、真实执行及证据 |
| SkillOpt | 根据反馈修订技能并验证候选修改 | 为迁移后回归验证及优化准入提供参考 |
| SkillAdaptor | 从失败轨迹定位错误并定点修订 | 按指令、依赖、权限或操作定位失败 |
| SkCC | 统一 IR、规则分析和跨框架格式生成 | 借鉴核心表示与目标生成分离 |
| SkillSmith | 工作流、操作分发、参考形态和边界契约 | 明确接口、执行限制、恢复与回退 |

**复现边界：** SkillOpt 阅读笔记明确记录官方门控函数三项离线检查通过，训练入口因缺少依赖未启动，论文性能未复现。本次审计未独立重跑这些检查。C2 早期 V1 曾开展样本获取、工具链尝试及故障夹具演练，但受模型服务、环境和跨平台验证条件限制，未完成端到端对照；这些材料仅作历史探索记录。其他论文以阅读和源码分析为主，未发现完整独立性能复现的证据。不得将作者实验结果写为本组实测结果。

## 3. 研究过程

前期结合论文阅读、团队 OpenClaw 生命周期源码地图和鸿蒙接入契约理解技能加载、执行及权限。第二阶段建立研究与发布双仓库的协作基线，固定三个技术方案的源码版本，完成机制比较。以乙组 74 条精查记录为基础选择九个样本；经两位 C2 负责人讨论，由 V1 实验型方案收敛为 V2 静态适用性评估。随后完成 SkillIR 字段、示例和绑定草案，建立公开仓库及导入工具。研究成果经 PR #18、#19、#21 和 #26 合并到主分支。

## 4. 主要成果与结论

### 4.1 C1：技术机制比较

完成统一九维比较表，涉及来源版本、输入输出、AOT 能力与依赖处理、AOT 结构和安全检查、JIT 反馈、缓存复用、宿主依赖、HarmonyOS 适用边界及验证状态。固定源码基线为 SkVM `632cefe`、SkCC `59faa3a`、Aeloon/SkillSmith `e5afaa1`。

SkVM 侧重能力差距适配、依赖绑定和反馈优化；SkCC 侧重统一结构、规则检查和多目标格式输出；SkillSmith 侧重操作边界、工作流组织与状态恢复。三者具有不同的适用场景，不能依据不同论文的性能结果直接排名。固定版本均未提供已验证的完整鸿蒙迁移链。静态检查不等于业务正确性或运行时权限强制。C1 区分论文设计、源码实现、项目推断和实际测试四类证据。

### 4.2 C2：SkillVM 路线覆盖能力评估 V2

固定九个样本：L1 为 adaptive-socratic-questioning、academic-paper-writing-style、davinci-first-principles；L2 为 weather、trello、meme-maker；L3 为 tmux、mcporter、peekaboo。

按输入与语义保留、能力分析与适配、工具与依赖、运行与宿主、反馈与优化、结果验证与追溯六维分析，分别标明已有机制、外部依赖、扩展需求及证据不足。

| 样本 | 适用性结论 |
| --- | --- |
| L1，3 项 | 主要依赖模型、指令、资源与上下文；优先研究指令适配与模型接入 |
| L2，3 项 | 业务能力取决于网络、文件、凭据、API 和渲染等工具；先落实工具绑定 |
| L3，3 项 | 取决于专门宿主能力，如持久终端、协议/进程或系统 UI；先决定运行架构 |

九个样本均有可定位的材料处理或适配入口，但不代表九个均可完整迁移。分类结果不是成功率，目的性样本也不能外推生态比例。V2 是唯一正式口径，不要求补交旧 V1 动态实验；完整源包复核、语义等价及运行性能仍有未验证项。

### 4.3 C3：SkillIR 规范草案

设计平台无关核心 IR 与 HarmonyOS 目标绑定分层的结构，记录来源版本、功能范围、任务操作、参数输出、依赖、副作用、授权、权限、缺口和证据。提供九个候选 JSON 示例及静态一致性检查脚本。

主要设计规则：区分完整功能、功能子集和远程执行；区分必需依赖、任选依赖及推荐配置；区分业务授权、应用权限和调用者权限；凭据只记录引用；缺少能力时显式登记。weather 当前天气摘要子集已定义候选操作、参数、输出、错误及 ArkTS 绑定，但未实现目标生成或运行。九个示例仍为未实现和绑定待验证；SkillIR 是规范草案，不是运行中的编译器。

### 4.4 C4A：公开发布基础设施

建立公开仓库 `nju-skills-group/openclaw-skills-for-harmony`，自有代码采用 MIT，第三方 Skill 独立审查并保留原许可证。具备 README、贡献指南、发布包约定、PR 模板及 CI。Node.js 导入器支持名称和路径检查、预览、文件复制及重复导入拒绝；五项自动化测试已通过 GitHub Actions。

导入器尚不自动配置 `skillProfiles`、构建 HAP 或真实调用。正式 Skill 数量为零，未达到原任务书的首批五个及三步导入调用标准。本次研究结项不将此项未完成工作冒充已完成。

## 5. 跨组成果与可选后续工作

甲组在特定 API 26 工程和设备上取得小艺调用自定义 ArkTS Skill、自建 Agent 应用内执行、天气 HTTP 业务以及端侧和云侧 A2A 的实际证据；其他设备仍存在自定义 Skill 加载失败。这些属于目标环境旁证，不是九个 IR 实例的运行验收。

乙组后续采用小艺 Work 独立 Skill 包路线，并有多种具体移植工程。Release Notes Generator 的源文件、OpenClaw 基线、Windows Work 业务对照和上架记录较完整，但本地实测包 0.1.0 与上架记录 1.0.0 尚未证明一致，语言和格式也有部分偏差。若开展首发，可优先接收其固定平台包，先区分小艺平台包和原 ArkTS 应用包的发布要求。若坚持 ArkTS 原生路线，可选 weather，但正式应用 Skill 系统调用仍未通过验收。以上均为可选延伸，不影响研究性工作的收尾。

## 6. 局限、审阅与最终结论

本研究存在目的性样本规模有限、完整包复核尚未全部完成、缺乏同条件工具性能对照、未实现通用鸿蒙适配器或生成器、目标绑定待验证等局限。

截至 12 月 4 日，C1、C2 V2、C3 及收口 PR #26 均已合并。结项审计的 94 项 C2/C3/普查数据一致性断言通过；十份现行文档所检查的 65 处行内相对链接均有目标文件或目录。V1 历史归档有 54 处失效相对引用（含重复），本结项分支修复这些相对引用并补充原固定提交索引；其中一处历史脚本未找到，保留缺失说明。上述检查不代表全部外部引用、语义或鸿蒙运行验证。PR #26 未见非作者成员正式批准记录，结项审阅人、日期和结论应据实补录。最新可选发布决定在本结项分支同步计划及导航，待成员审阅。

**结论：** Skill 跨平台迁移是语义保留、模型能力、工具实现、宿主环境和权限绑定的共同问题。现有 Skill 编译与优化技术能辅助部分适配工作，但不能自动创造缺失的业务和系统能力。丙组的研究成果可以作为未来手工移植、路线选型、统一描述及可复现验收的依据。

## 7. 成果与参考资料

研究仓库核验基线 [`a9b0878`](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/commit/a9b0878a3b2789b5f9408545d8ec59566807ffcc)。

- [六篇独立论文阅读笔记](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/tree/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/02-research/papers)
- [C1 九维比较表](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/blob/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/04-methodology/group-c/research/mechanism-comparison.md)
- [C2 V2 总报告](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/blob/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/04-methodology/group-c/evaluation/coverage-evaluation-v2.md)、[方法](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/blob/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/04-methodology/group-c/evaluation/evaluation-method-and-samples-v2.md)、[结果](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/blob/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/04-methodology/group-c/evaluation/evaluation-results-v2.md)
- [V1 历史实验固定提交](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/tree/d2cede7926507d13aea25455c5a2338e9c7d457c)
- [C3 SkillIR](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/blob/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/04-methodology/group-c/ir/skill-ir-v0.md)、[示例与检查脚本](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/tree/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/04-methodology/group-c/ir/examples)
- [统一收口 PR #26](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/pull/26)
- [发布仓库基线 e62f828](https://github.com/nju-skills-group/openclaw-skills-for-harmony/tree/e62f828e27c390cd865aa82dc171929b5d9e0862)、[CI 记录](https://github.com/nju-skills-group/openclaw-skills-for-harmony/actions/runs/41044998423)
- [甲组阶段报告](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/blob/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/experiment/group-a-results-report-2026-11-14.md)、[迁移选型指南](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/blob/a9b0878a3b2789b5f9408545d8ec59566807ffcc/docs/05-protocols/openclaw-to-harmonyos-skill-porting-guide.md)
- [Release Notes Generator 工程](https://github.com/nju-skills-group/nju-openclaw-harmony-skill/tree/a9b0878a3b2789b5f9408545d8ec59566807ffcc/code/ports/release-notes-generator)

核心论文原文：[Skill VM](https://doi.org/10.1145/3830418.3843874)；[SkCC](https://arxiv.org/abs/2605.03353v4)；[SkillSmith](https://arxiv.org/abs/2605.15215v1)。其余论文原文链接见独立阅读笔记。

## 8. 最终审阅记录

| 成果 | 当前状态 | 实际审阅者、日期及证据 |
| --- | --- | --- |
| C1 | 已合并，结项确认待补 | 待填写 |
| C2 V2 | 已合并，结项确认待补 | 待填写 |
| C3 v0 | 草案已合并，结项确认待补 | 待填写 |
| C4A | 已上线，基础 CI 通过 | 结项确认待填写 |
| C4B | 未完成，按最新安排作为可选延伸 | 本结项分支同步计划与导航，待审 |
