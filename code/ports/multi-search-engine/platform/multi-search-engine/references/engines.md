# 引擎和查询参数

| 区域 | 引擎 | HTTPS 查询模板 |
|---|---|---|
| cn | Baidu | `https://www.baidu.com/s?wd={keyword}` |
| cn | Bing CN | `https://cn.bing.com/search?q={keyword}&ensearch=0` |
| cn | Bing INT | `https://cn.bing.com/search?q={keyword}&ensearch=1` |
| cn | 360 | `https://www.so.com/s?q={keyword}` |
| cn | Sogou | `https://sogou.com/web?query={keyword}` |
| cn | WeChat | `https://weixin.sogou.com/weixin?type=2&query={keyword}` |
| cn | Shenma | `https://m.sm.cn/s?q={keyword}` |
| global | Google | `https://www.google.com/search?q={keyword}` |
| global | Google HK | `https://www.google.com.hk/search?q={keyword}` |
| global | DuckDuckGo | `https://duckduckgo.com/html/?q={keyword}` |
| global | Yahoo | `https://search.yahoo.com/search?p={keyword}` |
| global | Startpage | `https://www.startpage.com/sp/search?query={keyword}` |
| global | Brave | `https://search.brave.com/search?q={keyword}` |
| global | Ecosia | `https://www.ecosia.org/search?q={keyword}` |
| global | Qwant | `https://www.qwant.com/?q={keyword}` |
| global | WolframAlpha | `https://www.wolframalpha.com/input?i={keyword}` |

## 查询方式

- 精确短语用双引号，排除词用前导减号，备选词用大写 OR。站点用 site:，文件类型用 filetype:。Google 可按需尝试 intitle:、inurl:、intext:、分组、通配符与数字范围。各服务的操作符支持有差异，按实际结果核对筛选条件。Google 已停用 cache:。
- Google 和 Google HK 可根据需要附加 `tbs=qdr:h`、`qdr:d`、`qdr:w`、`qdr:m`、`qdr:y`，或尝试以 `tbs=cdr:1,cd_min:MM/DD/YYYY,cd_max:MM/DD/YYYY` 指定区间。可用 `hl`、`lr`、`cr`、`gl` 指定界面语言、结果语言和地区。图片、新闻、视频、图书和购物优先使用其对应页签，地图使用 Google Maps。
- 中文学术查询可尝试 `https://xueshu.baidu.com/s?wd={keyword}` 或 `https://cn.bing.com/academic/search?q={keyword}`。英文文献优先使用 `https://scholar.google.com/scholar?q={keyword}`。百度新闻入口为 `https://news.baidu.com/`。搜狗微信查询可把公众号名与主题放进查询词，结果核对公众号和文章原文。
- DuckDuckGo 支持以 `https://duckduckgo.com/?q={keyword}` 发起 Bangs 或工具查询。常用 Bang 包括 `!g`、`!b`、`!y`、`!sp`、`!brave`、`!gh`、`!so`、`!npm`、`!pypi`、`!mdn`、`!docs`、`!docker`、`!w`、`!wen`、`!wt`、`!imdb`、`!yt`、`!a`、`!e`、`!ali`、`!m`、`!maps`。可尝试 `kl` 区域参数和 `ia` 结果类型，工具查询示例为颜色转换、二维码、短链接、UUID 和 Base64。仅回传实际可见的工具结果，敏感值留在本地。
- Brave 可尝试 `tf=pw`、`tf=pm`、`tf=py` 与网页、新闻、图片或视频页签。已有公开 Goggles 规则时按 Brave 界面提供的入口应用。Startpage 可尝试 `time=day/week/month/year`、`language=english` 和相应结果页签。DuckDuckGo、Startpage、Brave 与 Qwant 可供用户按偏好选择，查询仍会发送给所选服务。
- WolframAlpha 适用于数学、单位换算、时区、日期、科学常数、统计和可用的动态知识源。可传入 `integrate x^2 dx`、`100 miles to km` 或 `10am Beijing to New York`。汇率、股价、天气与航班仅报告有时间口径的实际结果。

上游来源为 [ClawHub multi-search-engine v2.1.3](https://clawhub.ai/gpyangyoujun/skills/multi-search-engine)，发布账号为 gpyangyoujun。
