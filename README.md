![今日热榜速递](assets/banner.png)

# 🔥 今日热榜速递 | Hot Trends Daily

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![No Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)](#)
[![No API Key](https://img.shields.io/badge/API%20Key-not%20needed-brightgreen)](#)
[![Daily Digest](https://img.shields.io/badge/digest-daily-orange)](#自动运行)

每天自动把多个公开热榜榜单聚合成一份中文简报：GitHub 趋势、Hacker News、B 站热门、百度热搜，一眼看完今天全网在热什么。

> **English Summary:** A zero-dependency Python tool that aggregates public trending lists (GitHub Trending, Hacker News, Bilibili Popular, Baidu Hot Search) into a daily Chinese Markdown digest. No API keys, no tracking — just public lists.

## ✨ 功能特点

- **多源聚合**：4 个公开榜单一次抓完，按来源分组展示
- **自动去重**：同一条内容出现在多个榜单时只保留一次（去掉链接里的追踪参数后再比对）
- **热度直观**：每条都带热度，如 `26,951 stars`、`241万播放`、`790.5万热度`
- **零依赖、零 Key**：只用 Python 标准库，不用装任何包，不用注册任何账号
- **每天自动跑**：GitHub Actions 每天早晚各跑一次，简报自动提交回仓库
- **随心筛选**：`--only` 只看某一个榜单，`--limit` 控制总条数

> **English Summary:** Multi-source aggregation, cross-source deduplication, visible heat scores, zero dependencies, zero API keys, scheduled daily runs via GitHub Actions, and flexible filtering options.

## 🚀 快速开始

跟着下面 5 步走，第一次用也能 2 分钟跑起来。

**第 1 步：确认你装了 Python**

打开终端，输入下面这行，看到版本号（如 `Python 3.12.x`）就说明装好了：

```bash
python3 --version
```

要求 Python 3.10 或更新版本。没装的话去 [python.org](https://www.python.org/downloads/) 下载安装，安装时勾选 "Add Python to PATH"。

**第 2 步：下载这个项目**

```bash
git clone https://github.com/conveybarn-dot/hot-trends-daily.git
cd hot-trends-daily
```

不会用 git 也没关系：点仓库页面右上角绿色的 `<> Code` 按钮 → `Download ZIP`，解压后进文件夹就行。

**第 3 步：直接运行，不用安装任何东西**

```bash
python3 trends.py
```

**第 4 步：查看今天的简报**

运行完会告诉你简报存在哪，默认是 `digests/今天的日期.md`，比如 `digests/2026-11-28.md`，用记事本或任意编辑器打开就能看。

**第 5 步（可选）：只看你关心的榜单**

```bash
python3 trends.py --only bilibili,baidu
```

就这么简单。不用注册、不用填 Key、不用装依赖。

> **English Summary:** Requires Python 3.10+. Clone the repo, run `python3 trends.py`, and read the digest in `digests/YYYY-MM-DD.md`. No installation, no registration, no API keys.

## 🛠 用法

```
python3 trends.py [--limit 条数] [--out 输出路径] [--sources 源文件] [--only 源1,源2]
```

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--limit` | 30 | 简报总条数上限。各榜单轮流取一条，保证每个榜单都有份 |
| `--out` | `digests/YYYY-MM-DD.md` | 简报写到哪里 |
| `--sources` | `sources.json` | 自定义源配置文件，见下文“添加新数据源” |
| `--only` | 全部源 | 只抓某一个或几个源，用英文 id 或中文名，逗号分隔 |

常用例子：

```bash
python3 trends.py --limit 20              # 一共只要 20 条
python3 trends.py --only github            # 只看 GitHub 趋势
python3 trends.py --only bilibili,baidu    # 只看 B 站和百度
python3 trends.py --out my-trends.md       # 简报写到指定文件
python3 trends.py --help                   # 查看全部参数说明
```

> **English Summary:** `python3 trends.py [--limit N] [--out PATH] [--sources FILE] [--only id1,id2]`. Limit defaults to 30 total items, distributed round-robin across sources.

## 📋 示例输出

下面是今天真实跑出来的简报摘录（原文）：

```markdown
# 🔥 今日热榜速递 — 2026-11-28

> 共 30 条热榜，来自 4 个公开榜单。

## GitHub 趋势

### 1. elementalsouls / Claude-BugHunter — A Claude Code skill bundle for bug hunting…

**来源：**GitHub 趋势 · 🔥 26,951 stars

🔗 [打开看看](https://github.com/elementalsouls/Claude-BugHunter)

## B站热门

### 1. 《爱的缄默法则》首曝PV丨归来

**来源：**B站热门 · 🔥 241 万播放

🔗 [打开看看](https://www.bilibili.com/video/BV1qQykzCEwK)
```

完整简报见 [`digests/2026-11-28.md`](digests/2026-11-28.md)。

> **English Summary:** See the sample above or the full digest in `digests/2026-11-28.md`.

## 📡 数据源

| 榜单 | 抓取方式 | 状态 |
| --- | --- | --- |
| GitHub 趋势（GitHub Trending） | 公开 HTML 页面解析 | ✅ 已验证，实测 16 条 |
| Hacker News | 公开 RSS | ✅ 已验证，实测 30 条 |
| B 站热门（Bilibili Popular） | 公开 JSON 接口 | ✅ 已验证，实测 20 条 |
| 百度热搜（Baidu Hot Search） | 公开榜单页内嵌 JSON | ✅ 已验证，实测 51 条 |

上面 4 个源都经过实测：不登录、不填 Cookie 就能抓到。源列表在 [`sources.json`](sources.json) 里，每个源都写了中文名、英文名、抓取方式和备注。

### 为什么没有微博热搜和知乎热榜？

实测过，**目前做不到免登录抓取**，所以没写进去，也没编假数据：

- **微博热搜**：移动端接口会 302 跳转到新浪访客验证页，PC 端接口直接返回 403，必须登录或拿到访客 Cookie 才能抓。
- **知乎热榜**：接口返回 401“身份未经过验证”，榜单页返回 403，同样需要登录。

如果你有办法（比如愿意用自己的 Cookie），可以按下面“添加新数据源”的方法自己加一个源，欢迎提 PR。

> **English Summary:** 4 verified login-free sources (see table). Weibo Hot Search and Zhihu Hot List were tested and excluded: both require login/visitor verification and return 403/401 without it. No fake data is included.

## 🔧 添加新数据源（给想动手改代码的你）

想加一个新榜单，只需要两步：

**第 1 步：在 `sources.json` 里加一行**

```json
{
  "id": "mysource",
  "name": "我的榜单",
  "name_en": "My List",
  "method": "json",
  "url": "https://example.com/hot.json",
  "note": "公开接口，无需登录"
}
```

字段说明：`id` 是英文标识（命令行 `--only` 就用它）；`name` 是中文名；`name_en` 是英文名；`method` 是抓取方式（`rss` / `json` / `html` 三选一）；`url` 是榜单地址；`note` 是给人看的备注。

**第 2 步：在 `trends.py` 里写一个抓取函数并注册**

所有榜单最后都要变成统一的 `Item`：

```python
@dataclass
class Item:
    title: str    # 标题
    link: str     # 链接
    source: str   # 来源中文名
    rank: int = 0 # 在本榜单内的排名，从 1 开始
    heat: str = ""  # 热度，如“241万播放”“790.5万热度”
```

写一个 `fetch_xxx(source)` 函数，返回 `List[Item]`，再到 `FETCHERS` 字典里注册：

```python
FETCHERS = {
    "github": fetch_github_trending,
    "mysource": fetch_mysource,   # ← 加这一行
}
```

现成的工具函数可以直接用：`fetch_text(url)` 抓页面（自带浏览器 UA，失败返回 `None` 不抛异常）、`clean_text()` 去 HTML 标签、`normalize_link()` 去追踪参数、`dedupe()` 按链接去重、`format_heat()` 把 `7904840` 这种数字缩写成 `790.5万`。

> **English Summary:** To add a source: append one entry to `sources.json`, then write a `fetch_xxx(source) -> List[Item]` function in `trends.py` and register it in `FETCHERS`. Helpers provided: `fetch_text`, `clean_text`, `normalize_link`, `dedupe`, `format_heat`.

## ⏰ 自动运行

仓库里已经配好了 GitHub Actions（[`.github/workflows/daily.yml`](.github/workflows/daily.yml)）：

- **每天 00:00 和 12:00 UTC 各跑一次**，早晚各一份新鲜简报
- 跑完自动把 `digests/` 里的新简报提交回仓库
- 想立刻跑一次：去仓库的 **Actions** 标签页 → 选 **Daily Trends** → 点 **Run workflow**

Fork 过去就能用，不用改任何配置。

> **English Summary:** GitHub Actions runs the digest twice daily (00:00 and 12:00 UTC) and commits the results. Fork the repo and it works out of the box; manual runs are available from the Actions tab.

## ✅ 测试

测试只用标准库 `unittest`，不依赖网络（用本地样例数据测解析逻辑）：

```bash
python3 -m unittest discover -s tests -v
```

覆盖：4 个源的解析（含 GitHub 页面里 `<svg><path>` 图标干扰的回归测试）、链接去重、热度缩写、简报渲染、源文件加载、`--only` 过滤。

> **English Summary:** Run `python3 -m unittest discover -s tests -v`. Tests use local fixtures only — no network needed.

## 📁 项目结构

```
hot-trends-daily/
├── trends.py                  # 主程序（标准库 only）
├── sources.json               # 默认热榜源配置
├── digests/2026-11-28.md      # 实测生成的当天示例简报
├── assets/banner.png           # README 顶部横幅图
├── tests/test_smoke.py        # 冒烟测试（stdlib unittest）
├── .github/workflows/daily.yml# 每天 00:00 / 12:00 UTC 自动生成并提交简报
├── README.md
├── LICENSE                    # MIT
└── .gitignore
```

> **English Summary:** See the tree above. `trends.py` is the entry point; `sources.json` holds the source list; `digests/` holds generated digests.

## 🤝 参与贡献

欢迎提 Issue 和 PR：

- 发现某个源抓不到了（榜单改版是最常见的原因），提 Issue 告诉我们
- 想加新榜单，按上面“添加新数据源”的方法实现并附上测试
- 发现 Bug 或有改进想法，直接提 PR

> **English Summary:** Issues and PRs are welcome — especially new sources and fixes when a list changes its format.

## 📄 开源协议

MIT License，见 [LICENSE](LICENSE)。

> **English Summary:** MIT License — see [LICENSE](LICENSE).
