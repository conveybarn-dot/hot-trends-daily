"""Smoke tests for hot-trends-daily — stdlib unittest only, no network.

Run:  python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import trends  # noqa: E402

GITHUB_SAMPLE = """<html><body>
<article class="Box-row">
<h2 class="h3 lh-condensed"><a data-hydro-click="x" href="/octocat/hello-world">octocat / hello-world</a></h2>
<p class="col-9">A friendly demo repo.</p>
<a href="/octocat/hello-world/stargazers" class="Link"><svg></svg>1,234</a>
</article>
<article class="Box-row">
<h2 class="h3 lh-condensed"><a data-hydro-click="y" href="/someone/cool-tool">someone / cool-tool</a></h2>
<a href="/someone/cool-tool/stargazers" class="Link"><svg></svg>56</a>
</article>
</body></html>"""

HN_SAMPLE = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Show HN: A tiny OS</title><link>https://example.com/tiny-os</link></item>
<item><title>Why databases are hard</title><link>https://example.com/db-hard</link></item>
</channel></rss>"""

BILIBILI_SAMPLE = """{"code":0,"message":"OK","data":{"list":[
{"title":"测试视频一","bvid":"BV1xx411x7x1","short_link":"https://b23.tv/abc123",
 "stat":{"view":123456}},
{"title":"测试视频二","bvid":"BV1xx411x7x2","short_link":"https://b23.tv/def456",
 "stat":{"view":789}}
]}} """

BAIDU_SAMPLE = """<html><head></head><body>
{"component":"rankList","content":[
{"word":"测试热搜一","rawUrl":"https://www.baidu.com/s?wd=one","hotScore":"7904840"},
{"word":"测试热搜二","rawUrl":"https://www.baidu.com/s?wd=two","hotScore":"12345"}
]}
</body></html>"""


def _source(source_id, name="测试源"):
    return trends.Source(id=source_id, name=name, name_en="Test",
                         method="test", url="https://example.com")


class TestGitHubParsing(unittest.TestCase):
    def test_parse_trending(self):
        # 真实页面里描述段落前面有一个 <svg><path …> 图标，
        # 描述正则不能误匹配到 <path> 上（曾经因此带进一堆乱码）。
        sample = GITHUB_SAMPLE.replace(
            '<p class="col-9">A friendly demo repo.</p>',
            '<svg><path d="m8 14.25.345.666a.75.75 0 0 1-.69 0"></path></svg>'
            '<p class="col-9 color-fg-muted my-1 tmp-pr-4">'
            'A friendly demo repo.</p>')
        original = trends.fetch_text
        trends.fetch_text = lambda url, timeout=20: sample
        try:
            items = trends.fetch_github_trending(_source("github", "GitHub 趋势"))
        finally:
            trends.fetch_text = original
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].title,
                         "octocat / hello-world — A friendly demo repo.")
        self.assertEqual(items[0].link,
                         "https://github.com/octocat/hello-world")
        self.assertEqual(items[0].heat, "1,234 stars")
        self.assertNotIn("path", items[0].title)


class TestHackerNewsParsing(unittest.TestCase):
    def test_parse_rss(self):
        import xml.etree.ElementTree as ET
        root = ET.fromstring(HN_SAMPLE)
        titles = [n.findtext("title") for n in root.iter("item")]
        self.assertEqual(titles, ["Show HN: A tiny OS", "Why databases are hard"])

    def test_fetch_rss(self):
        original = trends.fetch_text
        trends.fetch_text = lambda url, timeout=20: HN_SAMPLE
        try:
            items = trends.fetch_hacker_news(_source("hackernews", "Hacker News"))
        finally:
            trends.fetch_text = original
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].title, "Show HN: A tiny OS")
        self.assertEqual(items[0].link, "https://example.com/tiny-os")
        self.assertEqual(items[0].rank, 1)


class TestBilibiliParsing(unittest.TestCase):
    def test_parse_json(self):
        import json
        data = json.loads(BILIBILI_SAMPLE)
        self.assertEqual(data["code"], 0)
        first = data["data"]["list"][0]
        self.assertEqual(first["title"], "测试视频一")
        self.assertEqual(first["short_link"], "https://b23.tv/abc123")

    def test_fetch_json(self):
        original = trends.fetch_text
        trends.fetch_text = lambda url, timeout=20: BILIBILI_SAMPLE
        try:
            items = trends.fetch_bilibili_popular(_source("bilibili", "B站热门"))
        finally:
            trends.fetch_text = original
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].title, "测试视频一")
        self.assertEqual(items[0].heat, "12.3 万播放")
        self.assertEqual(items[1].heat, "789播放")


class TestBaiduParsing(unittest.TestCase):
    def test_extract_rank_list(self):
        content = trends._extract_json_array(
            BAIDU_SAMPLE, '"component":"rankList","content":')
        self.assertIsNotNone(content)
        self.assertEqual(len(content), 2)
        self.assertEqual(content[0]["word"], "测试热搜一")
        self.assertEqual(content[0]["hotScore"], "7904840")

    def test_broken_page_returns_none(self):
        self.assertIsNone(
            trends._extract_json_array("<html>no data</html>",
                                       '"component":"rankList","content":'))

    def test_fetch_baidu(self):
        original = trends.fetch_text
        trends.fetch_text = lambda url, timeout=20: BAIDU_SAMPLE
        try:
            items = trends.fetch_baidu_hot(_source("baidu", "百度热搜"))
        finally:
            trends.fetch_text = original
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].title, "测试热搜一")
        self.assertEqual(items[0].heat, "790.5 万热度")
        self.assertEqual(items[0].rank, 1)


class TestHelpers(unittest.TestCase):
    def test_normalize_link_strips_trackers(self):
        a = trends.normalize_link("https://example.com/x?utm_source=rss&sa=fyb")
        b = trends.normalize_link("https://example.com/x")
        self.assertEqual(a, b)

    def test_dedupe_keeps_first(self):
        items = [
            trends.Item("A", "https://example.com/1?utm_source=rss", "X", 1),
            trends.Item("A again", "https://example.com/1", "Y", 1),
            trends.Item("B", "https://example.com/2", "X", 2),
        ]
        self.assertEqual(len(trends.dedupe(items)), 2)

    def test_format_heat(self):
        self.assertEqual(trends.format_heat("7904840"), "790.5 万")
        self.assertEqual(trends.format_heat("12345"), "1.2 万")
        self.assertEqual(trends.format_heat("999"), "999")
        self.assertEqual(trends.format_heat(""), "")


class TestRendering(unittest.TestCase):
    def test_render_groups_by_source(self):
        grouped = {
            "B站热门": [trends.Item("测试视频", "https://b23.tv/x", "B站热门",
                                 1, "12.3 万播放")],
            "百度热搜": [trends.Item("测试热搜", "https://www.baidu.com/s?wd=x",
                                 "百度热搜", 1, "790.5 万热度")],
        }
        sources = [_source("bilibili", "B站热门"), _source("baidu", "百度热搜")]
        md = trends.render_markdown(grouped, datetime(2026, 11, 29,
                                                      tzinfo=timezone.utc),
                                    sources)
        self.assertIn("# 🔥 今日热榜速递 — 2026-11-29", md)
        self.assertIn("## B站热门", md)
        self.assertIn("## 百度热搜", md)
        self.assertIn("12.3 万播放", md)
        self.assertIn("https://b23.tv/x", md)

    def test_render_empty_is_honest(self):
        md = trends.render_markdown(
            {}, datetime(2026, 11, 29, tzinfo=timezone.utc), [])
        self.assertIn("没有抓到任何热榜内容", md)


class TestSourcesFile(unittest.TestCase):
    def test_default_sources_load(self):
        sources = trends.load_sources(None)
        self.assertGreaterEqual(len(sources), 3)
        for src in sources:
            self.assertTrue(src.name)
            self.assertTrue(src.url.startswith("https://"))
            self.assertIn(src.id, trends.FETCHERS)

    def test_pick_only(self):
        sources = trends.load_sources(None)
        picked = trends.pick_sources(sources, "bilibili,baidu")
        self.assertEqual([s.id for s in picked], ["bilibili", "baidu"])
        picked = trends.pick_sources(sources, "B站热门")
        self.assertEqual(len(picked), 1)


if __name__ == "__main__":
    unittest.main()
