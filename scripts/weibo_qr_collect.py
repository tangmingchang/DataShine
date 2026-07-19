from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.crawler_service.app.crawler_core import collect_weibo_posts_visible


def main() -> None:
    parser = argparse.ArgumentParser(description="用户授权的微博扫码登录采集脚本")
    parser.add_argument("target_url", help="微博主页、搜索页或帖子列表页 URL")
    parser.add_argument("--max-posts", type=int, default=100)
    parser.add_argument("--output", default="outputs/weibo_posts.csv")
    args = parser.parse_args()

    result = collect_weibo_posts_visible(args.target_url, min(max(args.max_posts, 1), 10000))
    rows = result["posts"]
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["id", "author", "created_at", "text", "reposts_count", "comments_count", "attitudes_count"],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(result["message"])
    print(f"已导出 {len(rows)} 条帖子到 {output}")


if __name__ == "__main__":
    main()
