# model-usage 移植记录

移植尝试者：王师师（小艺适配与验证）。记录日期：2026-12-03。状态：离线子集通过本地验证，未上架。

| 对照项 | 移植前 | 小艺适配后 |
|---|---|---|
| 功能与运行方式 | 原版调用 CodexBar 采集宿主数据，也支持对已有 JSON 汇总费用。 | 移除宿主采集路径，显式接收 JSON，复用汇总算法并增加供应方校验与 BOM 兼容。 |

[原版脚本](source/scripts/model_usage.py) · [小艺脚本](platform/model-usage-xiaoyi/scripts/model_usage.py) · [原版测试](source/scripts/test_model_usage.py)

## 修改、结果与困难

原版通过本机 CodexBar CLI 采集数据，也支持读取导出的 JSON。适配时移除启动 CodexBar 的子进程和安装要求，要求显式传入 JSON，保留按 Codex／Claude、模型与日期汇总费用的逻辑。新增小艺云沙箱声明、中文触发说明、合成样例，补充 UTF-8 BOM 兼容与供应方校验。

**结果。** 按项目既有记录，7 组输出与上游逐字节一致，12 项上游单测通过，样例中两个模型分别汇总为 4.00 和 3.50 美元。由此可确认离线计算子集本地成功。现存平台记录止于账号登录页，缺少小艺实际调用 Python、读取附件和返回脚本输出的证据。作者确认本批仅 UI/UX 已上架，model-usage 未上架；其最终未上架原因未单独说明。[详细改动与验证记录](../model-usage/README.md) · [小艺包](../personal-xiaoyi/packages/model-usage-xiaoyi.zip)
