# Skills 移植清单

[王师师的小艺 Skill 移植记录](personal-xiaoyi/README.md) 汇总五项个人尝试的技术改动、验证结果、上架状态、阻碍及对应交付包。

| Skill | 说明 | 状态 |
|---|---|---|
| [HarmonyOS 官方音乐助手示例整理](./harmonyos-official-music-assistant/) | 应用 Skill 的 `SKILL.md`、ArkTS 执行入口、模块配置片段与模拟业务服务 | 可拷入 API 26+ Stage 工程；音乐播放为内存模拟 |

## 使用边界

本目录的 HarmonyOS 应用 Skill 示例基于华为官方 ArkTS Skill 指导整理，不等同于 Vibe Skill，也不代表所有鸿蒙 Agent 的 Skill 规范。接入目标 Agent 前，应核对该 Agent 的发现、描述文件、参数协议、执行入口和返回协议。
