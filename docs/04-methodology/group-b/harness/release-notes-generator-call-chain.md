# Release Notes Generator：Harness 调用链

## 版本与范围

案例原包为 sunny0826/release-notes-generator@1.0.0，包内 name 为 release-notes；目标小艺版为 release-notes-generator@0.1.0。

本机找到 OpenClaw 2026.10.3，CLI 报告提交 59cb447。以下源码均固定到该提交并实际读取，文件 blob SHA 见 [核对清单](../../../../code/ports/release-notes-generator/evidence/local/harness-source-review.json)。参考团队较早源码地图时，未将其 520302d8ee6 版本的实现直接冒充本版本。

本轮只追到宿主会话调用和技能读取工具返回；底层模型 SDK 全部工具循环与渠道渲染未逐函数审计。没有据此推断小艺内部使用相同代码。

## 源码位置

| 文件与入口 | 已核对职责 |
| --- | --- |
| [workspace-skill-sources.ts / resolveWorkspaceSkillSourcePlan](https://github.com/openclaw/openclaw/blob/59cb447/src/skills/loading/workspace-skill-sources.ts) | 生成多个技能来源根目录与 tier；包含 workspace 来源 |
| [local-loader.ts / loadSingleSkillDirectory](https://github.com/openclaw/openclaw/blob/59cb447/src/skills/loading/local-loader.ts) | 拼接 SKILL.md，安全读取，解析 frontmatter，检查 name/description，构造内部技能记录 |
| [skill-runtime.ts / prepareEmbeddedSkills](https://github.com/openclaw/openclaw/blob/59cb447/src/agents/embedded-agent-runner/skill-runtime.ts) | 准备运行时条目、snapshot、skillsPrompt 和 installedSkills；调用 buildSkillSnapshot、resolveSkillsPrompt、prepareInstalledSkillCatalog |
| [system-prompt.ts / buildAgentSystemPrompt](https://github.com/openclaw/openclaw/blob/59cb447/src/agents/system-prompt.ts) | 组装包含 Skills 指引的系统提示；不等于将所有技能正文无条件塞入提示 |
| [installed-skill-tools.ts / createInstalledSkillTools](https://github.com/openclaw/openclaw/blob/59cb447/src/agents/tools/installed-skill-tools.ts) | 注册 skills_search 和 skills_read。读取工具 execute 调用 readInstalledSkill，并返回 text content；读取不等于执行业务，也不增加权限 |
| [attempt.ts / runEmbeddedAttempt](https://github.com/openclaw/openclaw/blob/59cb447/src/agents/embedded-agent-runner/run/attempt.ts) | 编排技能、工具、系统提示、会话准备及执行阶段 |
| [attempt-session-runtime-prepare.ts / prepareEmbeddedAttemptSessionRuntime](https://github.com/openclaw/openclaw/blob/59cb447/src/agents/embedded-agent-runner/run/attempt-session-runtime-prepare.ts) | 准备会话运行环境和系统提示状态 |
| [attempt-execution-phase.ts / runEmbeddedAttemptExecutionPhase](https://github.com/openclaw/openclaw/blob/59cb447/src/agents/embedded-agent-runner/run/attempt-execution-phase.ts) | 内部 promptActiveSession 调用 activeSession.prompt，启动会话 Agent 循环并跟踪结束/超时等状态 |

## 案例流程

```mermaid
flowchart TD
  A[固定版技能目录与 SKILL.md] --> B[来源计划与目录加载]
  B --> C[解析元数据与准备 snapshot/catalog]
  C --> D[组装系统提示与可用技能工具]
  E[用户粘贴提交记录] --> F[会话 activeSession.prompt]
  D --> F
  F --> G[模型选择读取 release-notes]
  G --> H[skills_read.execute]
  H --> I[readInstalledSkill 返回正文 text]
  I --> J[模型按正文分类并生成 Markdown]
  J --> K[宿主返回用户可见回答]
```

图中模型工具循环为职责概括；已核对读取工具的 execute 返回和宿主 prompt 入口，未完整展开底层 SDK 调度实现。不得把图当成已运行成功轨迹。

## 移植到小艺时替换什么

| 原端职责 | 小艺对应与证据 |
| --- | --- |
| 查找、安装、读取目录 | Work 默认技能目录安装报告；W01 截图显示“查看技能 release-notes-generator” |
| OpenClaw 技能元数据与指令 | 改写为小艺包 SKILL.md；name 与目录统一，新增 module.json 版本配置 |
| 模型读取规则并生成文本 | W01 可见接口删除、新增导出、上传修复分别正确分类；维护项过滤 |
| 业务脚本、HTTP、App API | 本例不适用，原版和目标版均无这些业务依赖；模型服务的联网与技能业务联网应区分 |
| 用户界面呈现和调试轨迹 | 使用 Windows 小艺 Work 的回复与加载记录；小艺内部实现未获取 |

技能读取是工具调用，读取后的分类业务由模型完成。没有业务脚本并不意味着没有 Harness：技能发现、正文加载、会话上下文、模型执行与结果展示都由宿主承担。

## 实际验证范围

- 小艺：用户提供 W01 实际截图，可见技能查看步骤与正确业务结果。执行位置记为 Windows Work 客户端；云端/本地计算位置未确认，不阻止保留该结果。
- 原端：首次 T01 等待未返回而中断；改为显式 Node 26.1.0 后 T01 和 T02 均完成并取得 skills_read 轨迹，返回原包正文逐字一致。实际路由为 tool_call(id=skills_read)，不是直接暴露同名独立调用。T02 首轮中文加载前缀污染已保留，英文前缀复测核心断言通过。T01 有事实扩写，完整结论见基线记录。
- 不把 OpenClaw 静态源码路径、作者 evals 预期或小艺动态结果相互代替。
