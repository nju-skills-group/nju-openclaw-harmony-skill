# Incident Postmortem Assistant — 小艺 Work 移植

负责人：张庆涵（E3）。类别：描述与推理。

来源：[ClawHub 52yuanchangxing/incident-postmortem-assistant v1.0.0](https://clawhub.ai/52yuanchangxing/skills/incident-postmortem-assistant)，公开页面标为 MIT-0。本版独立改写核心工作流，未复制上游脚本。

将用户提供的服务故障材料转成有证据的无责复盘草案。安装目录包含 SKILL.md 与 module.json，无 HAP、ArkTS、外部接口或 Python 依赖。

## 安装

1. 将安装目录 ZIP 导入小艺开放平台，完成规范校验。
2. 在 Windows 小艺 Work 使用官方测试入口，确认技能可见。
3. 执行 [测试用例](evidence/work/test-cases.md)，保留实际输出与加载证据。
4. 验证通过后提交上架审核。

格式参照 [HarmonyOS Skill 开发规范](https://developer.huawei.com/consumer/cn/doc/doccenter-celia/skill-development-standards-0000002592931546/)。

当前状态（2026-12-01）：平台校验及安全扫描通过（BENIGN），Windows 小艺 Work v0.7.8 安装、加载与三个核心测试场景已验证；已提交小艺 Work 发布审核。平台列表同时显示“已上架”和“发布审核中”，市场公开可发现性尚未验证。

完整进展见 [工作流水](evidence/work/work-log-2026-12-01.md)。
