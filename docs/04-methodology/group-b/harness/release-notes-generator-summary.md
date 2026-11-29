# Release Notes Generator：一页汇报摘要

日期：2026-11-29。移植人：娄懿（ue-fn）；原端运行由本会话自动化执行，目标测试由娄懿操作。

- **功能**：将用户粘贴的提交记录生成中英文 Markdown 发版说明，区分破坏性变更、新特性、问题修复并过滤普通维护噪音。
- **来源**：ClawHub sunny0826/release-notes-generator@1.0.0；原包 name=release-notes；skill-card 与注册元数据声明 MIT-0，原始 ZIP 和哈希已本地保留。
- **实现**：目标 release-notes-generator@0.1.0。统一标识，补 module.json，中文化触发与输入规则，移除错误来源署名，明确缺字段、含糊信息与破坏性标记处理；全部差异列入移植记录。
- **实际输入与结果**：用户测试包含支持导出 PDF、修复空文件上传崩溃、删除 /v1/login 改用 /v2/login、更新开发依赖。截图实际输出分别归入新特性、问题修复、破坏性变更，并过滤开发依赖；未编造版本日期。输入完整提示未出现在截图中，按会话指导与可见输出记录，不伪造完整原始输入。
- **目标调用证据**：Windows 小艺 Work 截图显示“查看技能 release-notes-generator”。因此显式加载与本次分类内容检查通过。自动路由、云电脑执行位置、全部异常场景及上架尚未验证。
- **Harness 要点**：OpenClaw 固定提交 59cb447 的来源计划、SKILL.md 加载器、运行时 catalog 和 skills_read 工具已定位；技能正文作为模型指令，读取后无需业务脚本即可完成本例。小艺替换发现/加载/展示的宿主职责，不需要鸿蒙 App。
- **未完成项**：原平台 Node 26 复测 T01/T02 已完成并确认读取原包，T01 有事实扩写，T02 中文前缀首轮问题与修正复测已分别保存。小艺 W02 缺参检查通过。W03 已完成与原端 T02 的同输入业务对照，分类与过滤通过；英文正文正确但附中文解释、标题层级偏差，部分规则未通过。用户已提供平台上架记录截图：2026-11-29 20:26:47，版本 1.0.0，渠道为资源库和 Skill 广场。本地/实测包仍为 0.1.0，发布产物一致性与公开安装未验证，不宣称 Work 渠道已发布或全部约束通过。

入口：[移植工程](../../../../code/ports/release-notes-generator/README.md) · [移植记录](../../../../code/ports/release-notes-generator/port-record.md) · [源码调用链](release-notes-generator-call-chain.md) · [原端基线记录](../skill-baselines/e2/release-notes-generator/baseline-record.md)。
