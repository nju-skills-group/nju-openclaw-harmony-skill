# 文档逐行差异对比助手

- 负责人：祝一菲（GitHub: Tanyun-07）。
- 原始 Skill：[cnoder-wgh/doc-diff@1.0.0](https://clawhub.ai/cnoder-wgh/doc-diff)，MIT-0；固定来源与哈希见 `source/provenance.json`。
- 目标：`tanyun-doc-diff@0.2.0`，小艺 Work 云电脑中的独立 Skill；不等同于 ArkTS/HAP 应用 Skill。
- 功能子集：对比用户提供的两版短文本/Markdown，输出增加、删除、原文行号和不变行数。每版最多50行、8000字符，不提供PDF/Word提取、目录扫描或任意路径比较。
- 截至2026-12-06，用户截图的主状态为“已上架”，渠道状态为“发布审核中”；不声称所有渠道审核完成或外部账号已复现。

## 目录

`tanyun-doc-diff/` 为可打包的安装目录（SKILL.md、module.json、scripts/compare.py）；`source/` 为原始来源；`testing/` 为本地测试和固定输入；`evidence/work/` 为分版本实际输出、截图和状态说明；`port-record.md` 为改动和未完成项。

## 安装和运行

1. 安装目录内需要Python 3.10+及宿主授权的文件与执行工具；云电脑用户曾查询到Python 3.12.10。不能据此保证手机或所有小艺入口支持脚本。
2. 将 `tanyun-doc-diff/` 作为ZIP根目录打包，再上传小艺开放平台。检查打包结果保留3个文件及版本0.2.0，通过平台当前生成的Work安装提示安装。本仓库不提交短期签名下载链接。
3. 新建任务，使用本Skill比较old_text/new_text；空格敏感用例优先上传 `testing/inputs/D05-fixed-byte-attachment.txt`，让宿主直接使用附件字节，避免模型重写输入。
4. 要求保留本次实际输入、输出、receipt及命令和退出码。缺少授权工具时报告阻塞，不用模型心算代替脚本。

在本目录执行本地验证：

```sh
python3 -B testing/test_compare.py
python3 tanyun-doc-diff/scripts/compare.py --input testing/inputs/D05-format.json --output /tmp/docdiff-result.json --receipt /tmp/docdiff-receipt.json
```

输出路径须是实际可写的本任务目录，示例的/tmp路径适用于Linux；脚本不会覆盖已有输出文件。可按实际宿主更换路径。

## 验证状态

- 本地14项Python单元/CLI测试通过，覆盖空格、LCS重复行、50/51行及字符数边界、缺参、坏JSON、文件输出和覆盖保护。`testing/local-validation-at-build-time.json` 是早期快照，其not_run字段不代表后续平台状态；当前提交校验另存 `testing/delivery-validation.json`。
- 0.1.0/0.1.1的旧测试保留在版本目录：早期空格漏报和超限未拒绝不能删去，也不能充当0.2.0回归。
- 0.2.0界面报告已安装且compare.py --help可用；粘贴用例的回执显示输入旧文本已丢失双空格。改用固定TXT附件后，用户最终JSON正确报告标题和空格两行变化（unchanged_lines=1）。
- 对该最终附件运行尚未取得独立输入/结果/回执文件，未完成完整哈希链核验；0.2.0全套Work回归未完成。平台校验、安装及脚本执行自述不等于独立宿主证明。
- 安装目录是本地交付平台的候选源码；尚未取得最终平台导出包做逐字比较。

证据总览见 `evidence/work/README.md`。代码和文档使用AI辅助；现场结果来自本人远程操作及用户提供的对话记录。
