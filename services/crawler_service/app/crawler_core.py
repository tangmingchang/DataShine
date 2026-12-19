from __future__ import annotations

import json
import re
import time
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


DEFAULT_HEADERS = {
    "User-Agent": "DataShineCourseCrawler/1.0 (+educational microservice project)",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def is_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def extract_public_content(html: str, base_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    description = ""
    meta = soup.find("meta", attrs={"name": "description"})
    if meta and meta.get("content"):
        description = str(meta["content"]).strip()

    body = soup.find("article") or soup.find("main") or soup.body or soup
    paragraphs = [node.get_text(" ", strip=True) for node in body.find_all(["h1", "h2", "h3", "p", "li"])]
    text = "\n".join(part for part in paragraphs if part)
    links = []
    for anchor in soup.find_all("a", href=True)[:80]:
        label = anchor.get_text(" ", strip=True)[:80]
        links.append({"text": label, "url": urljoin(base_url, anchor["href"])})

    return {
        "url": base_url,
        "title": title,
        "description": description,
        "text": text[:12000],
        "links": links,
        "word_count": len(text),
    }


def _is_weibo_host(url: str) -> bool:
    host = (urlparse(url).netloc or "").lower()
    return "weibo.com" in host or "weibo.cn" in host


def fetch_public_url(url: str, timeout: int = 15) -> dict[str, Any]:
    if not is_http_url(url):
        raise ValueError("仅支持 http/https URL")
    if _is_weibo_host(url):
        raise ValueError(
            "微博页面不能用公开抓取 / get_web_content（未登录会被反爬，常见 HTTP 432）。"
            "请改用平台「微博扫码采集」：POST /api/v1/weibo/collect，或工作台数据采集页输入该 URL 后点采集。"
            "MCP 可先调用 plan_weibo_collection / weibo_authorized_collection_strategy。"
        )
    response = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    if response.status_code == 432:
        raise ValueError(
            f"目标站点拒绝匿名访问（HTTP 432）：{url}。"
            "若是微博，请改用扫码授权采集，不要用 get_web_content。"
        )
    response.raise_for_status()
    return extract_public_content(response.text, url)


def build_weibo_strategy() -> dict[str, Any]:
    return {
        "name": "微博用户授权帖子采集策略",
        "login_mode": "visible_qr_login",
        "scope": [
            "仅采集用户扫码登录后可见、且用户授权用于课程实验的数据。",
            "优先采集账号本人、公开主页、公开搜索结果或明确允许研究使用的页面。",
            "采集字段限定为帖子文本、时间、作者昵称、互动数和公开链接。",
        ],
        "workflow": [
            "启动可见浏览器会话并打开微博登录页，用户自行扫码完成登录。",
            "系统保存本地浏览器 storage state，用于同一用户后续实验会话复用。",
            "输入目标主页或搜索页 URL 后，服务按限速滚动并读取页面中已加载的公开帖子。",
            "抽取结果标准化为 CSV/JSON，再交给分析服务生成质量报告、描述统计和图表推荐。",
            "记录采集时间、目标 URL、采集数量和限速配置，便于课程报告中的可追溯性说明。",
        ],
        "rate_limit": {
            "min_interval_seconds": 3,
            "max_pages_per_task": 5,
            "max_posts_per_task": 10000,
            "backoff": "遇到登录过期、验证码、频控或权限提示立即停止任务，等待用户处理或缩小范围。",
        },
        "compliance": [
            "尊重 robots、网站条款和个人信息保护要求。",
            "不绕过验证码、不破解接口、不伪造身份、不采集未授权或非公开内容。",
            "不提供批量骚扰、画像监控、隐私追踪等用途；课程演示使用小样本数据。",
        ],
        "implementation": [
            "Playwright 使用 headed=True，展示真实登录页二维码，由用户自己扫码。",
            "抓取器只读取浏览器中正常渲染出的 DOM 或用户导出的 HTML。",
            "HTML/JSON 解析逻辑和公开网页解析逻辑在服务中独立，便于测试。",
        ],
    }


def parse_weibo_posts_from_html(html: str) -> list[dict[str, Any]]:
    posts = _parse_weibo_json_blobs(html)
    if posts:
        return posts
    return _parse_weibo_dom(html)


def _parse_weibo_json_blobs(html: str) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for fragment in _extract_json_objects(html):
        if "statuses" not in fragment and "mblog" not in fragment and "text_raw" not in fragment:
            continue
        for normalized in _json_candidates(fragment):
            try:
                data = json.loads(normalized)
            except json.JSONDecodeError:
                continue
            candidates.extend(_extract_statuses(data))
    return _dedupe_posts(candidates)


def _extract_json_objects(text: str) -> list[str]:
    objects: list[str] = []
    starts = [match.start() for match in re.finditer(r"\{", text)]
    for start in starts:
        depth = 0
        in_string = False
        escape = False
        for pos in range(start, len(text)):
            char = text[pos]
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    objects.append(text[start : pos + 1])
                    break
    return objects


def _json_candidates(fragment: str) -> list[str]:
    return [
        fragment,
        fragment.replace("&quot;", '"').replace("&amp;", "&"),
    ]


def _extract_statuses(node: Any) -> list[dict[str, Any]]:
    if isinstance(node, list):
        output: list[dict[str, Any]] = []
        for item in node:
            output.extend(_extract_statuses(item))
        return output
    if not isinstance(node, dict):
        return []

    output = []
    if "statuses" in node and isinstance(node["statuses"], list):
        output.extend(_extract_statuses(node["statuses"]))
    if "cards" in node and isinstance(node["cards"], list):
        output.extend(_extract_statuses(node["cards"]))
    if "mblog" in node and isinstance(node["mblog"], dict):
        output.extend(_extract_statuses(node["mblog"]))

    text = node.get("text_raw") or node.get("text") or node.get("content")
    if text and (node.get("id") or node.get("mid")):
        soup = BeautifulSoup(str(text), "html.parser")
        output.append(
            {
                "id": str(node.get("id") or node.get("mid")),
                "author": (node.get("user") or {}).get("screen_name", ""),
                "created_at": node.get("created_at", ""),
                "text": soup.get_text(" ", strip=True),
                "reposts_count": int(node.get("reposts_count") or 0),
                "comments_count": int(node.get("comments_count") or 0),
                "attitudes_count": int(node.get("attitudes_count") or 0),
            }
        )
    return output


def _parse_weibo_dom(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    posts: list[dict[str, Any]] = []
    selectors = [
        "article",
        "[data-testid*='post']",
        "[action-type='feed_list_item']",
        ".card-wrap",
        ".card9",
        ".card.m-panel",
        ".vue-recycle-list .card",
        ".wb-item",
        ".Feed_body_3R0rO",
    ]
    seen_nodes = []
    for selector in selectors:
        for node in soup.select(selector):
            if node in seen_nodes:
                continue
            seen_nodes.append(node)
            text_node = node.select_one(".weibo-text, .txt, [node-type='feed_list_content'], .detail_wbtext_4CRf9")
            text = (text_node.get_text(" ", strip=True) if text_node else node.get_text(" ", strip=True))
            if len(text) < 8:
                continue
            posts.append(
                {
                    "id": node.get("mid") or node.get("data-id") or node.get("id") or str(len(posts) + 1),
                    "author": _first_text(node, [".name", "[nick-name]", ".m-text-cut", "a"]),
                    "created_at": _first_text(node, ["time", ".from", ".time", "[title]"]),
                    "text": text[:2000],
                    "reposts_count": _metric_from_text(text, "转发"),
                    "comments_count": _metric_from_text(text, "评论"),
                    "attitudes_count": _metric_from_text(text, "赞"),
                }
            )
    return _dedupe_posts(posts)


def _first_text(node: Any, selectors: list[str]) -> str:
    for selector in selectors:
        hit = node.select_one(selector)
        if hit:
            value = hit.get("title") or hit.get_text(" ", strip=True)
            if value:
                return str(value).strip()
    return ""


def _metric_from_text(text: str, label: str) -> int:
    match = re.search(label + r"\s*(\d+)", text)
    return int(match.group(1)) if match else 0


def _dedupe_posts(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    seen = set()
    for post in posts:
        key = post.get("id") or post.get("text")
        if key in seen:
            continue
        seen.add(key)
        deduped.append(post)
    return deduped


def plan_visible_weibo_collection(target_url: str, max_posts: int = 100) -> dict[str, Any]:
    if not is_http_url(target_url):
        raise ValueError("target_url 必须是 http/https URL")
    if "weibo." not in urlparse(target_url).netloc and "m.weibo." not in urlparse(target_url).netloc:
        raise ValueError("微博采集策略仅接受微博域名页面")
    max_posts = min(max(int(max_posts), 1), 10000)
    interval = build_weibo_strategy()["rate_limit"]["min_interval_seconds"]
    if max_posts > 500:
        interval = 1.2
    elif max_posts > 100:
        interval = 2.0
    return {
        "target_url": target_url,
        "max_posts": max_posts,
        "estimated_min_seconds": max(30, int(max_posts * interval / 8)),
        "next_step": "调用 /api/v1/weibo/collect：平台会弹出浏览器扫码登录，登录后自动采集。",
    }


def _weibo_state_path() -> Any:
    from pathlib import Path

    # services/crawler_service/app/crawler_core.py -> project root
    return Path(__file__).resolve().parents[3] / ".local" / "weibo_storage_state.json"


def _cookie_map(context: Any) -> dict[str, str]:
    return {str(item.get("name")): str(item.get("value")) for item in context.cookies()}


def _is_weibo_logged_in(context: Any, page: Any) -> bool:
    cookies = _cookie_map(context)
    if cookies.get("SUB") or cookies.get("SUBP") or cookies.get("SCF") or cookies.get("WBPSESS"):
        return True
    url = (page.url or "").lower()
    if "login" in url or "passport" in url or "signin" in url:
        return False
    return False


def _merge_posts(*groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    for group in groups:
        merged.extend(group or [])
    return _dedupe_posts(merged)


def _looks_like_weibo_api(url: str) -> bool:
    lower = (url or "").lower()
    if "weibo." not in lower and "weibo.cn" not in lower:
        return False
    markers = (
        "/api/",
        "statuses",
        "container/getindex",
        "search/all",
        "search/find",
        "profile/info",
        "ajax/",
        "mblog",
    )
    return any(marker in lower for marker in markers)


def collect_weibo_posts_visible(target_url: str, max_posts: int = 100) -> dict[str, Any]:
    """Open a headed Chromium window for QR login, then scrape the target page."""
    plan = plan_visible_weibo_collection(target_url, max_posts)
    max_posts = plan["max_posts"]
    target_url = plan["target_url"]
    mobile_target = "m.weibo." in urlparse(target_url).netloc

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("未安装 Playwright，请先执行: pip install playwright && python -m playwright install chromium") from exc

    state_path = _weibo_state_path()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    posts: list[dict[str, Any]] = []
    api_posts: list[dict[str, Any]] = []
    login_required = True
    steps: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context_kwargs: dict[str, Any] = {
            "locale": "zh-CN",
            "viewport": {"width": 420, "height": 860} if mobile_target else {"width": 1280, "height": 860},
            "user_agent": (
                "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 "
                "(KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
                if mobile_target
                else None
            ),
        }
        if context_kwargs["user_agent"] is None:
            context_kwargs.pop("user_agent")
        if state_path.exists():
            context_kwargs["storage_state"] = str(state_path)
            steps.append("检测到本地登录态，尝试复用")
        context = browser.new_context(**context_kwargs)
        page = context.new_page()
        pending_responses: list[Any] = []

        def on_response(response: Any) -> None:
            try:
                if response.status >= 400:
                    return
                if _looks_like_weibo_api(response.url):
                    pending_responses.append(response)
            except Exception:
                return

        def drain_api_posts() -> None:
            while pending_responses:
                response = pending_responses.pop(0)
                try:
                    ctype = (response.headers.get("content-type") or "").lower()
                    if "json" not in ctype and "javascript" not in ctype and "text" not in ctype:
                        continue
                    body = response.text()
                    if not body or len(body) < 20:
                        continue
                    extracted = _parse_weibo_json_blobs(body)
                    if not extracted:
                        try:
                            extracted = _extract_statuses(json.loads(body))
                        except Exception:
                            extracted = []
                    if extracted:
                        api_posts.extend(extracted)
                except Exception:
                    continue

        page.on("response", on_response)

        try:
            steps.append("打开微博首页，检查登录状态")
            page.goto("https://m.weibo.cn/" if mobile_target else "https://weibo.com/", wait_until="domcontentloaded", timeout=60000)
            polite_sleep(2)
            drain_api_posts()
            if _is_weibo_logged_in(context, page):
                login_required = False
                steps.append("登录态有效，跳过扫码")
            else:
                steps.append("需要扫码登录，请在弹出窗口完成")
                login_url = "https://passport.weibo.cn/signin/login" if mobile_target else "https://weibo.com/login.php"
                page.goto(login_url, wait_until="domcontentloaded", timeout=60000)
                deadline = time.time() + 180
                while time.time() < deadline:
                    if _is_weibo_logged_in(context, page):
                        login_required = False
                        steps.append("扫码登录成功")
                        break
                    polite_sleep(1.5)
                if login_required:
                    raise RuntimeError("登录超时：请在弹出的浏览器窗口完成扫码登录后重试")

            context.storage_state(path=str(state_path))
            steps.append(f"进入目标页并滚动采集（上限 {max_posts}）")
            page.goto(target_url, wait_until="domcontentloaded", timeout=90000)
            polite_sleep(3)
            drain_api_posts()

            rounds = min(max(20, (max_posts + 7) // 8), 1200)
            interval = build_weibo_strategy()["rate_limit"]["min_interval_seconds"]
            if max_posts > 500:
                interval = 1.2
            elif max_posts > 100:
                interval = 2.0
            for index in range(rounds):
                html = page.content()
                drain_api_posts()
                posts = _merge_posts(api_posts, parse_weibo_posts_from_html(html))
                steps.append(f"第 {index + 1}/{rounds} 轮，已解析 {len(posts)} 条")
                if len(posts) >= max_posts:
                    break
                page.mouse.wheel(0, 3200 if mobile_target else 2600)
                try:
                    page.evaluate("window.scrollBy(0, Math.max(document.body.scrollHeight * 0.6, 1200))")
                except Exception:
                    pass
                for label in ("查看更多", "加载更多", "更多"):
                    try:
                        more = page.locator(f"text={label}").first
                        if more.count() > 0 and more.is_visible():
                            more.click(timeout=800)
                            break
                    except Exception:
                        continue
                polite_sleep(interval)
                drain_api_posts()
        finally:
            try:
                context.storage_state(path=str(state_path))
            except Exception:
                pass
            browser.close()

    rows = _merge_posts(api_posts, posts)[:max_posts]
    if not rows:
        raise RuntimeError("登录成功但未解析到帖子，请确认目标 URL 在登录后可见，或稍后再试")

    return {
        "target_url": target_url,
        "max_posts": max_posts,
        "collected": len(rows),
        "posts": rows,
        "login_reused": not login_required,
        "steps": steps,
        "message": f"已采集 {len(rows)} 条微博帖子",
    }


def polite_sleep(seconds: float = 3.0) -> None:
    time.sleep(max(seconds, 0.5))
