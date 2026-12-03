# 原端复现与证据说明

执行者：娄懿（ue-fn），原端运行由本会话自动化执行。使用自己的 Node 26.1.0、OpenClaw 2026.10.3 和 Provider 配置，不提交凭据。既有模型可能计费；回执 cost=0 不代表免费。

1. 建立独立测试工作区，将 source/upstream-1.0.0/SKILL.md 原样复制到 workspace/skills/release-notes/SKILL.md。不要覆盖其他工作区的同名技能。
2. 按 OpenClaw 配置指定该 workspace 和自己的模型。允许 read、skills_search、skills_read；本次轨迹通过 tool_call 路由 skills_read。
3. 为每条测试创建独立 session。业务输入见 tests/cases.json 的 T01/T02。T01 前缀“请先读取并使用已安装的 release-notes 技能完成以下请求。”；T02 前缀“First load and use the installed release-notes skill for the following request.”。前缀用于显式加载，不能用来证明自动选择。
4. 将完整请求保存为 UTF-8 prompt.txt，然后运行以下示意命令，替换模型引用和会话 UUID：

```powershell
openclaw agent --local --session-id <fresh-uuid> --model <provider/model> --message-file ./prompt.txt --thinking off --timeout 90 --json
```

原实验使用显式 Node 26.1.0 调用 openclaw.mjs，避免旧 PATH 选 Node 24。启动和清理可能另占耗时，不把 --timeout 理解为全部进程墙钟上限。

5. 私下保存原响应。export-baseline.cjs 从本目录 .local/state/agents/main/agent/openclaw-agent.sqlite 和 evidence/private/<case>-response.json 导出可公开 user/tool/assistant 轨迹；还需 evidence/baseline/<case>-run.json 的 sessionId 等元数据。脚本对应本实验 SQLite 结构，其他版本不能假定兼容。执行 node ./export-baseline.cjs，使用支持 node:sqlite 和 Zstd 的 Node 26。
6. 与 source/upstream-1.0.0/SKILL.md 比较读取工具实际返回正文。verification.json 保存本次逐字核验结果，-trace.json、-receipt.json、-answer.md 分别为轨迹、回执和实际回复。

公开副本中将本机移植目录替换为 <PORT_ROOT>；不输出完整系统提示、模型认证或数据库。原实验具体 session、提示和输出保留，未将历史失败改成预期答案。首次中断和英文加载前缀污染见基线记录。
