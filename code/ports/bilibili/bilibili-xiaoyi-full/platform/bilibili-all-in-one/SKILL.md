---
name: bilibili-all-in-one
description: 查询哔哩哔哩热门、榜单和视频数据，追踪互动指标，下载视频或提取音频，获取播放、分P、弹幕及字幕，转换或合并字幕，并上传、保存草稿、定时发布或编辑投稿。
---

# 视频工具箱

## 工具定义

- `bilibili_job_start` 接收模块、操作和参数，创建任务。投稿操作先产生待确认的任务。
- `bilibili_job_status` 通过任务编号查询状态、结果和可下载文件。
- `bilibili_job_confirm` 通过任务编号提交已向用户展示且获明确确认的单项投稿。

## 操作规程

按用户明确请求选取操作。视频参数接受当前后端支持的 BV 号或含 BV 号的官方链接。只有链接而意图不明时询问用户。文件参数使用已暂存素材的文件名。若文件缺失，询问用户相应的素材文件名。

| 模块 | 操作与参数 |
|---|---|
| hot_monitor | `get_hot`（page、page_size）、`get_trending`（limit）、`get_weekly`（number）、`get_rank`（category、limit） |
| downloader | `get_info`、`get_formats`（url），`download`（url、quality、format、page），`batch_download`（urls、quality、format） |
| watcher | `watch`、`get_stats`（url），`track`（url、interval 分钟、duration 小时），`compare`（urls） |
| subtitle | `list`（url），`download`（url、language、format），`convert`（input_path、output_format），`merge`（input_paths、output_format） |
| player | `play`、`get_playurl`（url、quality、page），`get_danmaku`（url、page、segment），`get_playlist`（url） |
| publisher | `upload`、`draft`、`schedule`（file_path、title、description、tags、category、cover_path，定时发布另需 schedule_time），`edit`（bvid、title、description、tags、cover_path、file_path） |

下载支持原模块提供的画质选项，实际画质取决于源视频及账号权限。字幕目标格式包括 srt、ass、vtt、txt、json，回退结果应注明来自语音识别或弹幕。定时发布用带明确时区的 ISO 8601 时间。

提交任务后查询状态。任务仍在排队或执行中时，告知任务编号和当前状态，供随后查询，避免反复提交同一操作。任务完成时返回实际结果及下载链接。任务中断且涉及投稿时，请用户先核对创作中心记录，再决定是否重新提交。

投稿任务应展示操作、稿件或素材、标题、简介、标签及适用的发布时间，取得用户对这份预览的明确确认后调用确认工具。用户修改内容时创建新的预览。账号凭证由服务端配置，素材准备和插件授权由部署方提供。
