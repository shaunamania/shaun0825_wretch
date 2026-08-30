import os
import re
import time
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import requests

# 基本設定
BASE_CATEGORY_URL = (
    "https://shaun0825.pixnet.net/blog/categories/5001313892"  # 目標分類
)
OUTPUT_DIR = "backup_articles"
IMAGES_DIR = os.path.join(OUTPUT_DIR, "images")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        " (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(IMAGES_DIR, exist_ok=True)


def sanitize_filename(filename):
    """清理檔案名稱中的非法字元"""
    return re.sub(r'[\\/*?:"<>|]', "", filename).strip()


def download_image(img_url):
    """下載圖片並返回本地相對路徑"""
    try:
        if not img_url or img_url.startswith("data:"):
            return None
        parsed = urlparse(img_url)
        ext = os.path.splitext(parsed.path)[1]
        if not ext or len(ext) > 5:
            ext = ".jpg"

        # 以 URL hash 或檔名命名
        img_name = f"img_{abs(hash(img_url))[:10]}{ext}"
        img_path = os.path.join(IMAGES_DIR, img_name)

        if not os.path.exists(img_path):
            resp = requests.get(img_url, headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                with open(img_path, "wb") as f:
                    f.write(resp.content)

        return f"./images/{img_name}"
    except Exception as e:
        print(f"  [!] 圖片下載失敗: {img_url} ({e})")
        return img_url


def get_all_post_links(category_url):
    """遍歷分類頁面，抓取所有分頁的文章連結"""
    post_links = []
    current_page = 1

    while True:
        page_url = f"{category_url}/{current_page}" if current_page > 1 else category_url
        print(f"正在掃描清單頁: 第 {current_page} 頁 ({page_url})")

        resp = requests.get(page_url, headers=HEADERS)
        if resp.status_code != 200:
            break

        soup = BeautifulSoup(resp.text, "html.parser")
        h2_tags = soup.find_all("h2")

        found_links = []
        for h2 in h2_tags:
            a = h2.find("a")
            if a and "/blog/posts/" in a.get("href", ""):
                found_links.append(a["href"])

        if not found_links:
            break

        for link in found_links:
            if link not in post_links:
                post_links.append(link)

        # 檢查是否有下一頁按鈕
        next_btn = soup.find("a", class_="next") or soup.find(
            "li", class_="next"
        )
        if not next_btn and len(found_links) == 0:
            break

        current_page += 1
        time.sleep(1)  # 禮貌性延遲

    return post_links


def scrape_post(post_url):
    """解析並下載單篇文章"""
    try:
        resp = requests.get(post_url, headers=HEADERS, timeout=10)
        if resp.status_code != 200:
            print(f"[X] 無法讀取文章: {post_url}")
            return

        soup = BeautifulSoup(resp.text, "html.parser")

        # 1. 抓取標題
        title_elem = soup.find("h2")
        title = (
            title_elem.get_text().strip()
            if title_elem
            else post_url.split("/")[-1]
        )

        # 2. 抓取時間 (痞客邦經典版型日期通常在 .publish-sub 或 li 結構內)
        date_str = ""
        date_elem = soup.find("li", class_="publish") or soup.find(
            "span", class_="publish"
        )
        if date_elem:
            date_str = " ".join(date_elem.stripped_strings)
        else:
            # 備用抓取法
            date_str = "Unknown Date"

        # 3. 抓取正文區域
        article_elem = (
            soup.find("div", class_="article-content-inner")
            or soup.find("div", class_="article-content")
            or soup.find("div", id="article-box")
        )

        if not article_elem:
            print(f"[X] 找不到文章內容: {title}")
            return

        # 4. 處理文章內的圖片
        for img in article_elem.find_all("img"):
            src = img.get("src") or img.get("data-src")
            if src:
                src = urljoin(post_url, src)
                local_img_path = download_image(src)
                if local_img_path:
                    # 替換為 Markdown 圖片標籤
                    img.replace_with(f"\n\n![]({local_img_path})\n\n")

        # 5. 轉換內文段落
        content_text = article_elem.get_text("\n\n").strip()

        # 6. 組合成 Markdown (含 YAML Frontmatter)
        filename_title = sanitize_filename(title)
        filename = os.path.join(OUTPUT_DIR, f"{filename_title}.md")

        md_content = f"""---
title: "{title}"
date: "{date_str}"
original_url: "{post_url}"
category: "My Story"
---

# {title}

**發布日期：** {date_str}  
**原始連結：** [{post_url}]({post_url})

---

{content_text}
"""
        with open(filename, "w", encoding="utf-8") as f:
            f.write(md_content)

        print(f"[✓] 成功備份: {title}")

    except Exception as e:
        print(f"[!] 解析失敗 {post_url}: {e}")


def main():
    print("=== 開始備份痞客邦文章 ===")
    post_links = get_all_post_links(BASE_CATEGORY_URL)
    print(f"共找到 {len(post_links)} 篇文章，準備開始下載內容與圖片...")

    for idx, link in enumerate(post_links, 1):
        print(f"[{idx}/{len(post_links)}] 處理中: {link}")
        scrape_post(link)
        time.sleep(1)  # 避免請求過於頻繁

    print("\n=== 所有文章與圖片備份完成！ ===")
    print(f"備份檔案已儲存至: {os.path.abspath(OUTPUT_DIR)}")


if __name__ == "__main__":
    main()


