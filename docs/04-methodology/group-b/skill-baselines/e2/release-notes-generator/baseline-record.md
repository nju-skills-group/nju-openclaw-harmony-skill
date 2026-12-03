# Release Notes Generator 原平台基线记录

## 2026-11-29 修复与复测

实际运行环境：Windows，OpenClaw 2026.10.3（59cb447），Node 26.1.0，Provider a1-deepseek，响应报告模型 deepseek-flash。使用独立会话、embedded agent --local，未经过 Gateway RPC。模型服务可能计费，回执 cost=0 不代表免费。

### 修改和原因边界

此前脚本通过 openclaw.cmd 调用，由旧环境将 Node 24.16.0 放在 PATH 前面。已改为直接调用现成 Node 26.1.0 与 openclaw.mjs，同时调整进程 PATH；没有更新 OpenClaw、修改旧实验配置或改写原包 SKILL.md。修改后运行正常返回。启动及结束清理也占耗时，不能单凭先前中断推断网络或认证故障；Node 切换是已验证可运行方案，不宣称已经排除所有其他因素。

英文用例首轮加载前缀误用中文，模型据此选择中文输出。这是测试设计污染，已保留该次实际输出与轨迹，改为英文前缀后重新运行。中文请求前缀是“请先读取并使用已安装的 release-notes 技能完成以下请求。”；英文请求前缀是“First load and use the installed release-notes skill for the following request.”。业务正文逐字来自原包 evals；显式指导读取，因此不验证自动选择。

### 真实结果

| 运行 | Skill 使用确认 | 实际结果与判断 |
| --- | --- | --- |
| T01 中文 | 已确认 tool_call 路由 skills_read，name=release-notes；工具返回正文与原包逐字相同 | 三类分类正确并过滤 README。自动填入日期，附原模板 Claude Code 署名；将并发死锁扩写为锁竞争，超出输入支持事实，记为质量问题。不是所有断言通过 |
| T02 中文前缀首轮 | 已确认读取原包 | 输出中文；语言受加载前缀影响，该轮不作为干净英文基线，历史保留 |
| T02 英文前缀复测 | 已确认读取原包 | 英文 Features 和 Bug Fixes 正确，未列破坏性变更章节，文档不列入分类条目；附有过滤说明并自行使用当天日期。核心作者断言通过，额外输出如实保留 |

原包要求中英文适配，但模板未明确缺失日期如何处理；自行填日期是观察差异，不冒充原包明确禁止项。死锁原因扩写属于业务事实扩写风险。

证据入口：[T01 实际输出](../../../../../../code/ports/release-notes-generator/evidence/baseline/T01-answer.md)、[T02 复测实际输出](../../../../../../code/ports/release-notes-generator/evidence/baseline/T02-answer.md)、[T02 首轮输出](../../../../../../code/ports/release-notes-generator/evidence/baseline/T02-chinese-wrapper-answer.md)、[读取核验](../../../../../../code/ports/release-notes-generator/evidence/baseline/verification.json)。同目录对应 -trace.json 保存脱敏 user/tool/assistant 内容，-receipt.json 保存运行回执。原始响应含完整系统提示，留在忽略目录 evidence/private/，不公开。

目标侧 W01 正常与 W02 缺参检查已通过；W01 与 T01/T02 不是完全相同输入，不将它们拼成严格成对对照。下一步以原包相同业务输入补小艺端输出，并注明模型不同。

---

# 首次尝试历史记录

日期：2026-11-29。执行者：本会话自动化执行；个人署名：娄懿（ue-fn）。状态：已尝试，未完成，不构成原端成功证据。

| 字段 | 记录 |
| --- | --- |
| 来源 | sunny0826/release-notes-generator@1.0.0；原包 name=release-notes；MIT-0 声明与来源见移植工程 source/ |
| 功能 | 从粘贴提交记录生成三类 Markdown 发版说明 |
| 系统与宿主 | Windows，OpenClaw 2026.10.3（CLI commit 59cb447）；使用此前项目隔离安装，不是系统 PATH 安装 |
| 模型 | 请求配置 a1-deepseek/deepseek-flash；未收到响应，不能确认本次实际服务端模型 |
| 安装 | 创建独立 .local/workspace/skills/release-notes，复制原包 SKILL.md；不改写原版指令，不覆盖旧实验工作区 |
| 配置 | 复用早期实验已有模型配置与加密凭据，仅在进程内加载；限制业务工具为 read、skills_search、skills_read；未提交密钥 |
| 调用 | OpenClaw agent --local，独立 session，--model a1-deepseek/deepseek-flash，--thinking off，--timeout 90，--json |
| 人为指导 | 请求前添加“请先读取并使用已安装的 release-notes 技能完成以下请求。”；因此本次意图是显式加载，不验证自动发现 |
| 预期 | 中文三类分类、过滤 README；具体输入和断言如下 |
| 实际输出 | 等待期间 stdout 文件为空，stderr 未提供可诊断错误，未取得会话轨迹；主动发送中断，执行会话最终 exit=1 |
| 状态判定 | 原因未定位，运行未完成；不能断定是认证、网络、模型或技能失败；不称功能失败或已通过 |
| 实际依赖 | 已观察 CLI 版本能返回；未观察技能加载或模型响应；模型服务配置不等于调用已发生 |
| 测试范围 | T01 启动尝试；T02 未运行；原包 evals 的 expected_output 只是作者预期 |
| Skill 使用确认 | 未确认；没有成功读取或加载轨迹 |
| 后续 | 单独定位 Agent 启动/配置阶段；取得原端回答与加载事件后，再对同输入跑小艺并比较 |

## T01 实际请求中的业务正文

```text
帮我根据以下 commit 记录生成一份中文的发版说明：
feat(auth): 新增企业微信登录
fix(db): 修复并发导致的数据死锁
chore: 更新 README.md
BREAKING CHANGE: 移除 v1 版本的 API 接口
```

预期：删除 v1 API 属于破坏性变更，企业微信登录为新特性，死锁为问题修复，过滤 chore。不要因模型措辞不同判失败。

## 复现与限制

早期本机专用运行脚本引用旧实验环境，未纳入公开交付。跨机器复现见移植目录 reproduction.md，使用自己的 OpenClaw 与 Provider 配置。隔离配置和原始响应位于被忽略的 .local/、evidence/private/。未将凭据或空响应包装成公开成功证据。

原运行脚本设置 --timeout 90，但没有及时形成可见返回，表明不能假设该选项覆盖所有宿主启动阶段；本轮中断以免持续等待，不擅自判定具体根因。
