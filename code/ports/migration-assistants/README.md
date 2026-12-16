# 甲组迁移辅助 Skill

当前版本为 0.4.0，已按职责拆分脚本与资源。诊断包只读分析，改写包负责迁移、代码编辑和打包。目标为系统小艺平台 Skill，Python 执行或委托按实际渠道验证；平台导入、小艺模型编排、真机调用及上架尚未完成。两者是自主辅助工具，不计为两个既有源 Skill 移植成功案例。

## 选题与使用方式

| 选题 | 用户输入 | 主要输出 | 边界 |
| --- | --- | --- | --- |
| 技能迁移诊断助手 `skill-migration-diagnose` | 源 ZIP、脚本及资源、必保功能与目标条件 | 真实文件哈希、AST 依赖清单、条件性路线与可执行迁移计划 | 静态检查不执行未知源脚本，也不证明所有动态依赖已发现 |
| 小艺 Skill 改写助手 `xiaoyi-skill-adapter` | 源 ZIP，可选诊断与成功基准 | 实际脚本及入口改写、资源保留、目标 ZIP、哈希、差异和测试结果 | 可编写的代码由助手完成；授权、部署与目标运行按真实条件验证 |

两个 Skill 独立使用，不需要互相安装。可将诊断摘要、完整源 ZIP 和真实 inventory 交给第二个续接。随包 Python 工具仅依赖标准库；平台须实际提供附件、任务文件访问及 Python 执行或委托能力。系统小艺是用户入口，不要求 Python 在手机本机运行。代码改写由模型实施，整包读写和打包由真实工具完成；固定 model-usage 另有可执行 AST 配方。

运行目录位于 [platform/](platform/)。两个包均含 SKILL.md、module.json 与 LICENSE，业务脚本和资源如下。旧 ZIP 留存为历史，后续使用 0.4.0。availableOn 是目标声明，不代表环境已联调。

| 包 | 入口 | 随包资源 | 代码职责 |
| --- | --- | --- | --- |
| 诊断助手 | scripts/analyze_skill.py | 无迁移配方或生成模板 | 仅 probe_runtime、inspect_package；没有创建任务、写入、删除、适配或打包函数 |
| 改写助手 | scripts/port_skill.py | assets/model-usage-offline.md、references/porting-recipes.md | 创建迁移任务、读写候选、检查差异、导入适配、固定配方及打包；不依赖诊断包 |

这次删除了旧的全量复制入口。改写工具在创建任务时自行读取源清单，不从诊断包导入实现。只读解析所需的基础算法在两份独立脚本中保留，诊断包不携带迁移代码。这里的只读指本工具实现和公开操作，不代替平台自身的权限与沙箱模型。

## 覆盖目标与已完成回归

用户要求是复现本项目已手动成功的迁移，包含脚本、资源、代码适配与包交付，而非只生成指令文本。以[案例覆盖与验收表](coverage.md)逐项收口。model-usage 与 UI/UX 均完成了本地工具链回归，不宣称已覆盖全部案例或系统小艺调用。

执行 [regression_model_usage.py](regression_model_usage.py)后，工具从固定原始 ZIP 出发进行 AST 改写、强制输入、BOM 与供应方校验，并生成实际 ZIP。七组输入的原版、自动生成版和手动版 stdout 与退出状态一致，生成版通过原有十二项单测，以及 BOM、供应方不符和缺输入检查。[实际回归记录](../../../output/migration-assistants/regression/model-usage-regression.json)中保留源哈希、生成包和结果。这是本地工具/配方回归，不是小艺模型自动调用链或系统调度证据。

UI/UX 从固定上游源码组装包，经两个辅助 Skill ZIP 的真实工具生成候选。31 组输入在三加载方式下共 93 项对照一致，12 项非法输入、3 项原 CLI 对照、2 份本地导出回读与资源缺失检查通过。入口代码由 Codex 按技能规程编写，未复制手动成品。见[验证报告](../../../docs/experiment/uiux-migration-assistants-validation-2026-12-11.md)与[实际结果](../../../output/migration-assistants/uiux-validation/uiux-regression.json)。这不代表小艺模型或系统调用已经通过。

## 从项目经验提炼的规则

| 项目案例 | 采用的规则 | 依据 |
| --- | --- | --- |
| weather 三路线 | 用户入口、执行位置与实现形态分开；逐请求关联真实工具与输出 | [对照记录](../../../docs/experiment/weather-three-route-comparison.md) |
| UI/UX | 分开判断算法复用、脚本调用、资料读取降级和输出交付 | [移植记录](../ui-ux-pro-max/port-record.md) |
| model-usage | 采集与离线处理分开，明确省略功能；精确金额依赖实际脚本 | [详细记录](../model-usage/README.md) |
| 乙组文档差异 | 算法正确仍需输入保真，不能把模型整理过的文本当原始文件 | 乙组《skill 移植实践总结》第 4.2.2、5.2 节 |
| 乙组 MCPorter | 运行时、真实授权、连接复用、业务状态和生命周期分别验证 | 乙组报告第 4.3.2、5.3 节 |
| Bilibili | 功能子集与完整能力的部署成本分别说明 | [个人索引](../personal-xiaoyi/README.md) |
| G1-M1 与个人调用实验 | 构建、注册、调用、回传分开登记；设备结果不相互替代 | [交付总结](../../../docs/experiment/g1-m1-delivery-summary-2026-11-08.md) |

经验用于提出检查条件，没有将历史成功或受阻结果外推为平台普遍结论。辅助工具目前也没有通过 SkillVM 自动完成迁移的能力。

## 本地校验与打包

使用 Python 3.12 与 PyYAML 6.0.3。PyYAML 仅为开发侧 YAML 解析依赖，不随 Skill 发布，不要求系统小艺安装它。

```powershell
python code/ports/migration-assistants/build.py
python -B -m unittest discover -s code/ports/migration-assistants -p 'test_*.py' -v
python -B code/ports/migration-assistants/regression_model_usage.py
python -B code/ports/migration-assistants/regression_uiux.py migrate --output-root output/migration-assistants/split-validation-0.4.0/uiux
python -B code/ports/migration-assistants/regression_uiux.py compare --output-root output/migration-assistants/split-validation-0.4.0/uiux
```

如采用项目临时依赖目录，设置 PYTHONPATH 为项目 tmp/migration-assistants-python 后运行；可使用 Codex 提供的打包 Python 路径。输出在 [output/migration-assistants/](../../../output/migration-assistants/)，包含独立 ZIP 和 manifest.json。

build.py 按各包独立文件集检查结构、语法、许可、入口与 ZIP 字节一致性。诊断实现位于 runtime/diagnose，迁移实现和资源位于 runtime/port，不再使用旧 monolith。35 项本地测试通过，包含实际 ZIP 的只读检查、拒绝越职责操作、无隐藏迁移函数及改写包独立产出；model-usage 和 UI/UX 的拆分后回归通过，详见[拆分验证记录](../../../docs/experiment/migration-assistants-role-split-validation-2026-12-16.md)。检查不等于完整 YAML Schema、全部语义等价或平台审核通过。

## 平台与真机验收

按 [测试操作手册](tests/manual.md)执行。[cases.json](tests/cases.json)提供十二个完整输入与断言，均为自建测试夹具；尚未执行模型行为或系统小艺测试，不能把预期写成实测。

官方资料核对日期为 2026-12-11：

- [Skill 开发规范](https://developer.huawei.com/consumer/cn/doc/service/skill-development-standards-0000002592931546/)：平台包格式及字段基线。
- [导入 Skill](https://developer.huawei.com/consumer/cn/doc/service/import-skill-0000002592931542/)：通过开放平台上传导入包。
- [Skill 真机测试](https://developer.huawei.com/consumer/cn/doc/service/skill-real-machine-testing-0000002592771628/)：发布到测试组，在小艺主对话验证。
- [上架流程](https://developer.huawei.com/consumer/cn/doc/service/skill-process-introduction-0000002623211171/)与[审核规范](https://developer.huawei.com/consumer/cn/doc/doccenter-celia/skill-review-standards-0000002623371049/)：公开分发按平台实际审核结果登记。

这些来源为字段及流程参考，不是本包已通过平台审核的证明。当前访问开放平台会进入华为账号登录页，尚未导入两个新包。
