# Bilibili All-in-One 小艺适配

原版是 ClawHub 的 Bilibili All-in-One v1.0.24，作者为 enoyao（wscats）。适配包含小艺 Skill、云插件接口和复用原版六个 Python 模块的后端。原项目的授权声明见 [GitHub](https://github.com/wscats/bilibili-all-in-one/blob/main/LICENSE)，ClawHub 发布记录见 [v1.0.24](https://clawhub.ai/wscats/skills/bilibili-all-in-one)。

## 部署与素材

这套后端按单个 B 站账号、单个受信任操作者设计，可用于小艺私人测试。平台插件密钥验证的是插件调用方。公开发布前，需要完成逐用户登录、任务和素材隔离，并验证目标渠道能取得经用户授权的身份。否则多人调用会共享同一账号与任务空间。

1. 在 backend 目录构建镜像 `docker build -t bilibili-xiaoyi .`。首次转写需要下载 faster-whisper 模型。持久化挂载 `/data`，让容器内的 service 用户有写权限。
2. 通过服务端密钥配置设置 `XIAOYI_PUBLIC_URL`（HTTPS 网关地址）与 `XIAOYI_PLUGIN_KEY`（至少 32 字符的随机密钥）。需要投稿或高画质时，对同一受控实例设置原版所需的 `BILIBILI_SESSDATA`、`BILIBILI_BILI_JCT` 和可选的 `BILIBILI_BUVID3`。凭证只在服务端配置。
3. 用 HTTPS 网关转发到容器的 8000 端口，保留一个 Uvicorn worker。把用于投稿和字幕转换／合并的素材拷贝到 `/data/inbox`，在小艺对话中提供文件名。将暂存文件作为只读素材管理，更新内容时使用新的文件名。小艺聊天附件的直接上传还需要平台联调。
4. 服务端在 `/data/jobs` 留存输出，在 SQLite 留存任务状态。成功任务的下载链接有效期为 15 分钟，通过查询状态可以重新取得。重启会把运行中的任务标成中断。投稿中断后先去 B 站创作中心核对结果。部署方按需要定期清理输出并配置磁盘配额。

## 小艺云插件配置

在云插件中选 RESTful 与 Header 鉴权。请求头名为 `X-Xiaoyi-Key`，值是上一步服务端密钥。三个接口均使用 POST，输入输出为 JSON。

| 工具名 | 路径 | 请求体 |
|---|---|---|
| bilibili_job_start | /jobs | `{"module":"hot_monitor","action":"get_hot","params":{"page_size":5}}` |
| bilibili_job_status | /status | `{"job_id":"实际任务编号"}` |
| bilibili_job_confirm | /confirm | `{"job_id":"已确认的投稿任务编号"}` |

在目标小艺渠道调试工具，核对其实际注册名，再导入 platform 下的 Skill。若控制台自动加工具名前缀，同步更新 SKILL.md 和 module.json。部署和工具注册来自小艺云插件配置，Skill ZIP 只包含 Skill 本身。参见 [华为创建云插件](https://developer.huawei.com/consumer/cn/doc/service/create-plugin-0000002733287128/) 和 [华为 Skill 插件配置](https://developer.huawei.com/consumer/cn/doc/service/skill-plugin-0000002592771624/)。

联调时分别验证热门与排行榜、下载后的文件与实际编码、追踪的多次快照、字幕转换与合并、播放和弹幕、投稿预览与确认。投稿用专用测试账号和有权发布的测试素材，优先验证草稿。
