# 两个迁移辅助 Skill 职责拆分与重新验证

日期：2026 年 12 月 16 日。交付版本：0.4.0。已完成脚本与资源的物理拆分、本地职责验证、业务回归和上传包生成；系统小艺实测及平台审核仍未完成。

## 1. 最终包结构

```text
skill-migration-diagnose/
  SKILL.md
  module.json
  LICENSE
  scripts/analyze_skill.py

xiaoyi-skill-adapter/
  SKILL.md
  module.json
  LICENSE
  scripts/port_skill.py
  assets/model-usage-offline.md
  references/porting-recipes.md
```

诊断包共 4 个文件，只公开 probe_runtime 与 inspect_package。其源码不含任务创建、文件写入/删除、迁移配方和打包函数，也不导入改写模块。只读检查在内存读取 ZIP 和 AST，结果通过 JSON 返回标准输出，不解压到磁盘或执行源代码。

改写包共 6 个文件，保留 11 个操作：环境探测、创建迁移任务、读取候选、写入、删除、范围计划、验证、打包、差异、本地导入适配与固定费用汇总配方。创建任务时返回自身所需的源清单，因此不依赖诊断 Skill 安装或代码导入。生成模板和迁移案例仅随改写包交付。

两份脚本为自包含实现，保留各自需要的只读解析基础逻辑；没有把旧全量脚本改名后继续复制到诊断包。旧 runtime/migration_tools.py 已移除，历史 ZIP 和历史实验记录仍保留。

## 2. 拆分后验证

| 检查 | 实际结果 |
| --- | --- |
| 包结构、入口和资源归属 | 诊断 4 文件，改写 6 文件；CRC、元数据及源码/ZIP 字节一致性通过 |
| 诊断只读检查 | 分析前后工作目录文件及哈希一致，没有解压落盘；源脚本中的写文件语句未执行 |
| 拒绝迁移操作 | 对诊断入口发送创建任务、写入、删除、计划、打包、适配和配方请求，7 种均拒绝且无文件变化 |
| 无隐藏迁移功能 | 直接检查诊断模块，迁移函数不存在；代码不包含文件写入、删除、提取或 ZIP 写入调用 |
| 改写包独立运行 | 只通过改写入口创建候选、编辑配置、打包，二进制资源保留，源脚本未执行；不导入诊断模块 |
| 本地测试套件 | 35 项通过，涵盖原有 30 项与新增 5 项角色边界检查 |
| model-usage 回归 | 拆分后的诊断脚本读取原包，改写脚本执行配方；7 组输出与原版、手动版一致，12 项原单测通过；BOM、缺输入及供应方错误检查通过 |
| UI/UX 回归 | 从固定源包调用两个 0.4.0 ZIP 内的不同入口，写入新代码并打包；31 组业务输入、3 种加载方式形成的 93 项对照全部一致 |
| UI/UX 其他检查 | 12 项非法输入、3 项原 CLI 对照、2 份本地导出回读及资源删除/恢复检查通过；24 个 CSV、core.py、LICENSE 共 26 文件保持字节一致 |
| 工具产物审计 | 最终 ZIP 中的两个入口分别与实际执行脚本哈希一致，手动版 32 文件与归档一致 |

UI/UX 本轮由 Codex 按两个 Skill 的规程驱动实际脚本工具；迁移代码仍由模型生成。系统小艺模型编排、Python 委托和正式导入审核没有以本地结果替代。原始输入沿用固定上游源码组装包，不冒充当年的 ClawHub ZIP 原件。

## 3. 证据与交付

- [两个上传包及入口/操作/文件哈希清单](../../output/migration-assistants/manifest.json)
- [诊断包 0.4.0](../../output/migration-assistants/skill-migration-diagnose-0.4.0.zip)
- [改写包 0.4.0](../../output/migration-assistants/xiaoyi-skill-adapter-0.4.0.zip)
- [职责边界测试](../../code/ports/migration-assistants/test_role_boundaries.py)
- [35 项本地测试的实际运行日志](../../output/migration-assistants/split-validation-0.4.0/unit-tests.txt)
- [model-usage 实际结果](../../output/migration-assistants/split-validation-0.4.0/model-usage/model-usage-regression.json)
- [UI/UX 实际结果](../../output/migration-assistants/split-validation-0.4.0/uiux/uiux-regression.json)
- [UI/UX 工具与产物审计](../../output/migration-assistants/split-validation-0.4.0/uiux/artifact-audit.json)
- [当前上架文案](../../code/ports/migration-assistants/publishing.md)

新回归保存在 split-validation-0.4.0，没有覆盖此前 UI/UX 或 model-usage 的历史记录。复查入口及函数表以 0.4.0 的 SKILL.md 与 manifest.json 为准，不再引用旧的 migration_tools.py。
