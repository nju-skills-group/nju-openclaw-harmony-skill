# 版本更新说明生成器 · 小艺平台移植

移植人：娄懿（ue-fn）。将用户粘贴的提交记录生成中英文 Markdown 发版说明，区分破坏性变更、新特性、问题修复，过滤普通维护噪音。运行包无脚本、外部业务接口或 App 依赖。

## 来源与版本

- 上游：[sunny0826/release-notes-generator@1.0.0](https://clawhub.ai/sunny0826/skills/release-notes-generator)，原包 name 为 release-notes。skill-card 与注册元数据声明 MIT-0；固定原始文件、许可声明与哈希见 source/。
- 本地移植与实测包：release-notes-generator@0.1.0。目录和 name 一致，新增小艺 module.json。
- 平台上架页面：1.0.0，2026-11-29 20:26:47，渠道为资源库、Skill 广场。[发布截图与版本边界](evidence/work/publication-record.md)。未取得平台导出包，不能将 1.0.0 与本地 0.1.0 认定为相同构建。

## 安装和复现

在本目录使用 PowerShell 打包：

```powershell
Compress-Archive -LiteralPath ./release-notes-generator -DestinationPath ./release-notes-generator-0.1.0.zip
```

在小艺开放平台导入 ZIP，来源选基于开源项目修改，应用/元服务命名空间选 personal。Skill 不需要关联 App 或业务工具。按平台当前入口下载安装包到 Work 默认技能目录；在新会话显式请求使用 release-notes-generator 后粘贴记录，保存加载步骤和实际输出。Windows 客户端已测，底层云端/本地执行位置未确认；不宣称鸿蒙设备或云电脑已验证。

原 OpenClaw 环境和证据导出方法见 [复现说明](reproduction.md)。ZIP、运行时、账号配置、完整系统提示和数据库不入库。

## 实测结论

- 原端：OpenClaw 2026.10.3（59cb447）、Node 26.1.0、deepseek-flash。T01 中文与 T02 英文均取得读取轨迹，返回原包 SKILL.md 正文逐字一致。T01 分类正确但扩写死锁原因；T02 中文前缀污染首轮与修正复测分别保留。
- 小艺：W01 可见技能加载及正确分类；W02 缺参时要求正文、不编造变更；W03 英文输入分类和过滤正确，但附中文说明、标题层级偏离模板。核心业务通过，语言和格式部分偏差。
- [英文同输入对照](comparison.md)、[具体移植与状态](port-record.md)、[Work 证据](evidence/work/README.md)。不作同模型性能比较，也不宣称全部约束通过。
- 资源库与 Skill 广场已有上架记录。Work 渠道上架、公开搜索安装、自动路由、市场同类能力对照、发布产物一致性仍未验证。

## 交付入口

- [原平台基线](../../../docs/04-methodology/group-b/skill-baselines/e2/release-notes-generator/baseline-record.md)
- [Harness 源码调用链](../../../docs/04-methodology/group-b/harness/release-notes-generator-call-chain.md)
- [一页汇报摘要](../../../docs/04-methodology/group-b/harness/release-notes-generator-summary.md)
- tests/cases.json：前两个业务输入逐字来自原包 evals，其余为扩展用例，不全部冒充已测。
- evidence/local/：本地格式检查与固定源码核对清单；不代表平台动态验收。

规范参考：[华为 Skill 规范](https://developer.huawei.com/consumer/cn/doc/service/skill-development-standards-0000002592931546/)。
