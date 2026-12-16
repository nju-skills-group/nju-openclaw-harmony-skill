# 两个迁移辅助 Skill 的小艺 Work 测试反馈归档

归档日期：2026 年 12 月 16 日。来源：项目负责人在本次对话中转交的小艺 Work 测试回复。实际运行日期、客户端版本、测试所用设备和完整工具原始日志未随本次材料提供。以下为反馈的结构化整理，不是报告编写者重新执行的测试。

## 1. 安装与扫描

用户没有采用此前系统小艺真机测试方案，而是将两个 Skill 直接交给小艺 Work 下载、扫描、安装并测试。Work 报告安装路径为 ~/.openclaw/workspace/skills/。

| Skill | 回执版本 | 回执缩略哈希 | skill-scope 结果 |
| --- | --- | --- | --- |
| xiaoyi-skill-adapter | 0.4.0 | feb2c72d…95473 | ACCEPT（安全） |
| skill-migration-diagnose | 0.4.0 | 204abac5…5efce | ACCEPT（安全） |

缩略哈希按用户原文保留，既未补全，也未据此宣称与本地交付 ZIP 字节相同。扫描接受表示当次扫描结论，不替代完整安全审计、平台审核或公开上架。

## 2. weather：只读诊断和真实迁移构建

样本仅含一个 SKILL.md，包含 curl 命令。诊断 probe_runtime 返回 Python 3.12.10，zipfile、ast 支持正常。inspect_package 返回文件清单、SKILL.md 哈希、name/description/homepage 标量元数据、空 Python 列表及源 ZIP SHA-256；回执称未执行源脚本，符合只读设计。

改写助手完成 probe_runtime、start_migration、put_file、set_plan、validate_candidate、build_candidate。任务建立 source/candidate 快照；新 SKILL.md 保留天气触发条件与 wttr.in 请求格式，移除 curl 本地执行依赖；新增 module.json，版本 0.1.0。计划登记 scope、excluded、requirements，其中联网天气数据获取为 unverified。

静态校验 passed，0 错误、1 条预期警告：target capability unverified: 联网天气数据获取。真实生成 weather-port-0.1.0.zip 和 manifest.json，包含 ZIP 与逐文件哈希。反馈产物位置为 /tmp/adapter_test/ws/migration-…/output/。

结论：支持两个辅助工具在当次 Work 环境的诊断和迁移构建能力，不证明生成的 weather 候选已经完成实际天气联网查询。

## 3. skill-creator：多脚本保留与候选代码执行

Work 将测试对象称为 OpenClaw 官方 skill-creator。回执中的输入包共 7 文件：SKILL.md、license.txt 和 scripts/ 下 5 个 Python 文件。源版本/commit、完整哈希及原包未随本次反馈提供，因此报告将其登记为本次 skill-creator 测试样本，不另行认证上游身份。

诊断助手正确列出 7 文件和逐文件 SHA-256，识别 name/description 与 license.txt；5 个 Python 文件的 AST 均解析通过，列出函数。导入分析区分 argparse/re/zipfile/unittest 等标准库、quick_validate/package_skill 等本地模块，并将 yaml 标为 external-or-unknown，揭示 PyYAML 依赖。

改写助手建立独立 job，保存源快照和 inventory；改写 SKILL.md 的宿主说明，保留硬性规则、编辑流程、校验/打包/新建命令，补充 PyYAML 缺失时的降级说明；新增 module.json，版本 0.1.0，availableOn 为 pc/cloudSandbox/localSandbox。计划声明 preservePaths: ["scripts/", "license.txt"]。

静态校验 passed，0 错误、2 条预期警告（脚本执行和 PyYAML 依赖尚未验证），差异为 SKILL.md 修改、module.json 新增。构建生成 8 文件 ZIP，即改写后 SKILL.md、module.json、5 个原样保留脚本和 license.txt，manifest 含哈希。

随后回执报告以 python3 -B 执行候选自带 test_quick_validate 与 test_package_skill，两组均通过，EXIT=0；quick_validate.py 对临时 demo 输出 Skill is valid!；当次环境可用 PyYAML 6.0.3。反馈没有给出两组单元测试的测试方法总数，报告不补造数量。运行结果补充证明该环境满足前述执行及 PyYAML 条件，但未提供重新生成的 manifest，不能推定原 warning 已从文件中消失。

反馈产物位置为 /tmp/test2/ws/migration-0fe9eb13…/output/skill-creator-port-0.1.0.zip。

## 4. 证据用途

本次反馈可作为小艺 Work 实际使用结果纳入甲组与整组结项报告，并应标明“据用户转交的 Work 回执”。未下载的远端产物不登记为本地归档文件；两个辅助 Skill 的系统小艺主对话、鸿蒙手机本地执行、开放平台审核与市场上架均不由这些反馈替代。该边界是结果说明，不构成期末结项前新增任务。
