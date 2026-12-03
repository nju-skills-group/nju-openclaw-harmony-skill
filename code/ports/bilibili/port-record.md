# bilibili 移植记录

移植尝试者：王师师（小艺适配与验证）。记录日期：2026-12-03。状态：两个方案已打包，未上架。

| 对照项 | 移植前 | 小艺适配后 |
|---|---|---|
| 功能与运行方式 | Bilibili All-in-One v1.0.24 在 Python 模块中处理下载、字幕、热榜、追踪、播放和投稿。 | 轻量版只保留公开查询与投稿准备。完整版将六模块放在后端，通过云插件启动、查询和确认任务。 |

[上游](https://github.com/wscats/bilibili-all-in-one) · [后端代码](bilibili-xiaoyi-full/backend/) · [平台代码](bilibili-xiaoyi-full/platform/)

## 修改、结果与困难

| 路线 | 实际修改 | 功能边界与结果 |
|---|---|---|
| 公开视频版 1.1.0 | 用内置网络工具访问公开视频、分 P、热门和排行榜等公开入口，校验返回状态；受限时给官方页面。将投稿流程收窄为准备文案并引导用户进入创作中心 | 已打包。保留公开查询和投稿准备；下载、高权限操作与自动投稿不在这条路线的交付范围内 |
| All-in-One 1.2.0 | 小艺侧调用启动、查询状态、确认三个云插件接口；后端复用下载、热榜、播放、投稿、字幕、追踪六个 Python 模块，用 SQLite 保存任务状态，容器管理运行依赖 | 已有平台包和后端工程。作者确认服务器部署仍是阻碍，未上架；线上端到端运行尚待验证 |

小艺 Work 实测 8 项公开接口查询：热门、字幕列表和弹幕可用，全站榜单与期数列表不稳定，视频详情、指定期内容和分区榜单重复失败。[逐接口测试与问题记录](issues.md)

完整版增加了长任务、账号与素材管理。按工程说明，当前按单账号、单个受信任操作者设计。完成服务器部署后，若公开供多人使用，还需解决用户身份、任务和素材隔离。轻量版可以独立解释功能裁剪，完整版可用于说明保留原功能带来的部署成本。[部署说明](bilibili-xiaoyi-full/README.md) · [轻量包](../personal-xiaoyi/packages/bilibili-public-video-xiaoyi-1.1.0.zip) · [完整版小艺包](../personal-xiaoyi/packages/bilibili-all-in-one-xiaoyi-1.2.0-skill.zip) · [开发包](../personal-xiaoyi/packages/bilibili-all-in-one-xiaoyi-1.2.0-dev.zip)
