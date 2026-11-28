"""今日热榜速递 — 把多个公开热榜榜单聚合成一份中文简报。

只用 Python 标准库，零第三方依赖、零 API Key。

用法：
    python3 trends.py                      # 默认抓全部源，共 30 条
    python3 trends.py --limit 20           # 一共只要 20 条
    python3 trends.py --only bilibili,baidu # 只抓 B 站和百度
    python3 trends.py --out my-trends.md   # 写到指定文件
    python3 trends.py --sources my.json    # 用自己的源配置文件

默认输出：digests/YYYY-MM-DD.md
"""

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

VERSION = "1.0.0"
DEFAULT_SOURCES = Path(__file__).resolve().parent / "sources.json"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Safari/537.36"
)

# 热榜抓取时常见的追踪参数，归一化链接时去掉，避免同一条内容被当成两条。
TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term",
                   "utm_content", "spm", "rsv_dl", "sa", "from_source"}


@dataclass
class Item:
    """归一化后的一条热榜内容，所有源都先变成这个样子再输出。"""
    title: str
    link: str
    source: str            # 来源中文名，如“GitHub 趋势”
    rank: int = 0          # 在本榜单内的排名，从 1 开始
    heat: str = ""         # 热度，如“1.2 万播放”“790 万热度”“3,456 stars”


@dataclass
class Source:
    """一个热榜源的配置，对应 sources.json 里的一条。"""
    id: str                # 英文标识，如 github
    name: str              # 中文名，如 GitHub 趋势
    name_en: str           # 英文名
    method: str            # 抓取方式：rss / json / html
    url: str
    note: str = ""         # 给人看的备注


# ---------------------------------------------------------------------------
# 通用小工具
# ---------------------------------------------------------------------------

def fetch_text(url, timeout=20):
    """抓一个 URL 的文本内容，失败返回 None（不抛异常，单个源挂了不影响其他源）。"""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
        print(f"  ! 抓取失败 {url}：{exc}", file=sys.stderr)
        return None
    for encoding in ("utf-8", "gbk", "gb2312"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def clean_text(text):
    """去掉 HTML 标签和多余空白，顺便把 &amp; 之类的实体还原。"""
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_link(link):
    """去掉链接里的追踪参数和尾巴上的斜杠，用于跨源去重。"""
    if not link:
        return ""
    link = link.strip()
    parsed = urllib.parse.urlparse(link)
    query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    query = [(k, v) for k, v in query if k not in TRACKING_PARAMS]
    clean = parsed._replace(
        query=urllib.parse.urlencode(query), fragment="").geturl()
    return clean.rstrip("/")


def dedupe(items):
    """按归一化后的链接去重，保留第一次出现的（排名更靠前的）。"""
    seen = set()
    out = []
    for item in items:
        key = normalize_link(item.link) or item.title
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def format_heat(heat):
    """热度数字太长时缩写一下，如 7904840 -> 790万。"""
    if not heat:
        return ""
    if heat.isdigit():
        n = int(heat)
        if n >= 100_000_000:
            return f"{n / 100_000_000:.1f} 亿".replace(".0 ", " ")
        if n >= 10_000:
            return f"{n / 10_000:.1f} 万".replace(".0 ", " ")
        return f"{n:,}"
    return heat


# ---------------------------------------------------------------------------
# 各榜单的抓取与解析（每个源一个函数，返回 List[Item]）
# ---------------------------------------------------------------------------

def fetch_github_trending(source):
    """GitHub Trending：公开 HTML 页面，按仓库卡片解析。"""
    page = fetch_text(source.url)
    if not page:
        return []
    items = []
    for block in page.split('<article class="Box-row">')[1:]:
        # 注意：真实页面里 <a> 的 href 前面还有 data-hydro-click 等属性，
        # 所以这里用 [^>]* 允许 href 前面有任意属性。
        m = re.search(r'<h2[^>]*>\s*<a [^>]*href="(/[^"/]+/[^"/]+)"', block)
        if not m:
            continue
        path = m.group(1).strip()
        owner, repo = path.strip("/").split("/", 1)
        title = f"{owner} / {repo}"
        # 注意：描述段落的 class 是 col-9……；不能用 <p[^>]*> 这样写，
        # 因为它会误匹配到 <path>（SVG 图标）一直取到后面的 </p>，带进一堆乱码。
        desc = re.search(r'<p class="col-9[^"]*">(.*?)</p>', block, re.S)
        stars = re.search(r'stargazers"[^>]*>.*?</svg>\s*([\d,]+)', block, re.S)
        heat = f"{stars.group(1)} stars" if stars else ""
        if desc:
            title = f"{title} — {clean_text(desc.group(1))}"[:120]
        items.append(Item(title=title, link=f"https://github.com{path}",
                          source=source.name, rank=len(items) + 1, heat=heat))
    return items


def fetch_hacker_news(source):
    """Hacker News：公开 RSS，标题+链接，排名即热度顺序。"""
    text = fetch_text(source.url)
    if not text:
        return []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return []
    items = []
    for node in root.iter("item"):
        title = node.findtext("title") or ""
        link = node.findtext("link") or ""
        if title and link:
            items.append(Item(title=clean_text(title), link=link.strip(),
                              source=source.name, rank=len(items) + 1))
    return items


def fetch_bilibili_popular(source):
    """B 站热门：公开 JSON 接口 api.bilibili.com/x/web-interface/popular。"""
    text = fetch_text(source.url)
    if not text:
        return []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    if data.get("code") != 0:
        print(f"  ! B 站接口返回 code={data.get('code')}", file=sys.stderr)
        return []
    items = []
    for entry in data.get("data", {}).get("list", []):
        title = entry.get("title", "").strip()
        bvid = entry.get("bvid", "")
        view = entry.get("stat", {}).get("view")
        link = entry.get("short_link") or (
            f"https://www.bilibili.com/video/{bvid}" if bvid else "")
        if title and link:
            items.append(Item(title=title, link=link, source=source.name,
                              rank=len(items) + 1,
                              heat=f"{format_heat(str(view))}播放"
                              if view is not None else ""))
    return items


def _extract_json_array(text, marker):
    """从一段文本里找到 marker 后面的第一个 JSON 数组（按括号配对截取）。"""
    start = text.find(marker)
    if start < 0:
        return None
    start = text.find("[", start)
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "[":
            depth += 1
        elif text[i] == "]":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def fetch_baidu_hot(source):
    """百度热搜：公开榜单页，热榜数据以 JSON 嵌在 HTML 里。"""
    page = fetch_text(source.url)
    if not page:
        return []
    content = _extract_json_array(page, '"component":"rankList","content":')
    if not content:
        return []
    items = []
    for entry in content:
        word = (entry.get("word") or "").strip()
        url = entry.get("rawUrl") or entry.get("url") or ""
        score = entry.get("hotScore", "")
        if word and url:
            items.append(Item(title=word, link=url, source=source.name,
                              rank=len(items) + 1,
                              heat=f"{format_heat(str(score))}热度"
                              if score else ""))
    return items


# 源 id -> 抓取函数。加新源时在这里注册一个函数，再往 sources.json 里加一行。
FETCHERS = {
    "github": fetch_github_trending,
    "hackernews": fetch_hacker_news,
    "bilibili": fetch_bilibili_popular,
    "baidu": fetch_baidu_hot,
}


# ---------------------------------------------------------------------------
# 源配置加载与主流程
# ---------------------------------------------------------------------------

def load_sources(path=None):
    """读 sources.json，返回 Source 列表。文件缺失或损坏时报错退出。"""
    path = Path(path) if path else DEFAULT_SOURCES
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"源配置文件读不出来 {path}：{exc}", file=sys.stderr)
        sys.exit(1)
    sources = []
    for entry in raw:
        sources.append(Source(id=entry["id"], name=entry["name"],
                              name_en=entry.get("name_en", entry["name"]),
                              method=entry.get("method", ""),
                              url=entry["url"],
                              note=entry.get("note", "")))
    return sources


def pick_sources(sources, only):
    """--only 过滤：按 id 或中文名/英文名匹配，逗号分隔。"""
    if not only:
        return sources
    wanted = [w.strip().lower() for w in only.split(",") if w.strip()]
    picked = [s for s in sources
              if s.id.lower() in wanted
              or s.name.lower() in wanted
              or s.name_en.lower() in wanted]
    if not picked:
        print(f"没有匹配到源：{only}。可用源："
              + "、".join(f"{s.id}（{s.name}）" for s in sources),
              file=sys.stderr)
        sys.exit(1)
    return picked


def collect(sources, limit):
    """逐个抓源，失败的源跳过并提示；各源轮流取一条，保证简报里每个源都有份。

    返回按来源分组的 {源名: [Item]}，总条数不超过 limit。
    """
    per_source = {}
    for source in sources:
        print(f"正在抓取 {source.name}（{source.url}）……")
        fetch = FETCHERS.get(source.id)
        if fetch is None:
            print(f"  ! 源 {source.id} 没有对应的抓取函数，已跳过", file=sys.stderr)
            continue
        items = dedupe(fetch(source))
        print(f"  完成：{len(items)} 条")
        if items:
            per_source[source.name] = items
    grouped = {}
    total = 0
    round_robin = True
    while round_robin and total < limit:
        round_robin = False
        for name, items in per_source.items():
            if total >= limit:
                break
            taken = grouped.setdefault(name, [])
            if len(taken) < len(items):
                taken.append(items[len(taken)])
                total += 1
                round_robin = True
    return grouped


def render_markdown(grouped, day, sources):
    """把分组后的热榜渲染成中文 Markdown 简报。"""
    total = sum(len(v) for v in grouped.values())
    lines = [
        f"# 🔥 今日热榜速递 — {day.strftime('%Y-%m-%d')}",
        "",
        f"> 共 {total} 条热榜，来自 {len(grouped)} 个公开榜单。"
        "由 [hot-trends-daily](https://github.com/conveybarn-dot/hot-trends-daily) 生成"
        "——无需 API Key、不追踪，只抓公开榜单。",
        "",
        "## 榜单",
        "",
    ]
    for source in sources:
        if source.name in grouped:
            lines.append(f"- {source.name}（{source.name_en}）")
    lines.append("")
    if not grouped:
        lines += [
            "今天没有抓到任何热榜内容，可能是网络问题或榜单接口变了。",
            "可以试试 `python3 trends.py --only bilibili` 单独抓一个源看看。",
            "",
        ]
    for source in sources:
        items = grouped.get(source.name)
        if not items:
            continue
        lines.append(f"## {source.name}")
        lines.append("")
        for item in items:
            heat = f" · 🔥 {item.heat}" if item.heat else ""
            lines.append(f"### {item.rank}. {item.title}")
            lines.append("")
            lines.append(f"**来源：**{item.source}{heat}")
            lines.append("")
            lines.append(f"🔗 [打开看看]({item.link})")
            lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"_由 hot-trends-daily 于 "
                f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC 生成。_")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="今日热榜速递：聚合多个公开热榜榜单，生成一份中文 Markdown 简报。")
    parser.add_argument("--limit", type=int, default=30,
                        help="简报总条数上限，默认 30")
    parser.add_argument("--out", default=None,
                        help="输出路径，默认 digests/YYYY-MM-DD.md")
    parser.add_argument("--sources", default=None,
                        help="自定义源配置文件路径，默认 sources.json")
    parser.add_argument("--only", default=None,
                        help="只抓某一个或几个源，逗号分隔，如 --only bilibili,baidu")
    args = parser.parse_args(argv)

    if args.limit < 1:
        parser.error("--limit 至少要是 1")

    sources = pick_sources(load_sources(args.sources), args.only)
    grouped = collect(sources, args.limit)
    total = sum(len(v) for v in grouped.values())
    day = datetime.now(timezone.utc)
    out = Path(args.out) if args.out else (
        Path(__file__).resolve().parent / "digests" / f"{day:%Y-%m-%d}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(grouped, day, sources), encoding="utf-8")
    print(f"完成：{total} 条 → {out}")


if __name__ == "__main__":
    main()
