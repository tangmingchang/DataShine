from services.crawler_service.app.crawler_core import (
    build_weibo_strategy,
    extract_public_content,
    parse_weibo_posts_from_html,
)


def test_extract_public_content_from_html():
    html = """
    <html>
      <head><title>Open Data Page</title><meta name="description" content="demo"></head>
      <body>
        <article><h1>Report</h1><p>First paragraph.</p><p>Second paragraph.</p></article>
        <a href="/dataset.csv">dataset</a>
      </body>
    </html>
    """

    result = extract_public_content(html, "https://example.com/reports/1")

    assert result["title"] == "Open Data Page"
    assert "First paragraph." in result["text"]
    assert result["links"][0]["url"] == "https://example.com/dataset.csv"


def test_weibo_strategy_has_compliance_guardrails():
    strategy = build_weibo_strategy()

    assert strategy["login_mode"] == "visible_qr_login"
    assert strategy["rate_limit"]["min_interval_seconds"] >= 3
    assert "不绕过验证码" in "".join(strategy["compliance"])
    assert "用户授权" in "".join(strategy["scope"])


def test_parse_weibo_posts_from_html_supports_embedded_json():
    html = """
    <script>
    window.__wb = {"statuses":[
      {"id":"501","text_raw":"新品上线，欢迎体验","created_at":"Sat Jul 18 18:00:00 +0800 2026",
       "user":{"screen_name":"DataLab"},"reposts_count":3,"comments_count":5,"attitudes_count":20}
    ]};
    </script>
    """

    posts = parse_weibo_posts_from_html(html)

    assert posts[0]["id"] == "501"
    assert posts[0]["author"] == "DataLab"
    assert posts[0]["text"] == "新品上线，欢迎体验"
