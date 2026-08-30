import glob
import os
import re
from datetime import datetime
import markdown

INPUT_DIR = "backup_articles"
OUTPUT_HTML = "index.html"


def parse_markdown_file(filepath):
    """解析 Markdown 檔案中的 Frontmatter 和正文"""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # 提取 Frontmatter (YAML 區塊)
    title = os.path.splitext(os.path.basename(filepath))[0]
    date_str = "未知時間"
    category = "My Story"
    original_url = ""

    fm_match = re.search(r"^---\s*\n(.*?)\n---\s*\n(.*)", content, re.DOTALL)
    if fm_match:
        yaml_text, body = fm_match.groups()
        for line in yaml_text.splitlines():
            if line.startswith("title:"):
                title = line.replace("title:", "").strip().strip('"\'')
            elif line.startswith("date:"):
                date_str = line.replace("date:", "").strip().strip('"\'')
            elif line.startswith("category:"):
                category = line.replace("category:", "").strip().strip('"\'')
            elif line.startswith("original_url:"):
                original_url = (
                    line.replace("original_url:", "").strip().strip('"\'')
                )
    else:
        body = content

    # 移除自動生成的重複標題或引導行
    body = re.sub(r"^#\s+.*\n+", "", body)
    body = re.sub(r"\*\*發布日期：\*\*.*\n+", "", body)
    body = re.sub(r"\*\*原始連結：\*\*.*\n+", "", body)
    body = re.sub(r"^---\s*\n+", "", body)

    # 轉換 Markdown 為 HTML (支援換行 nl2br)
    html_content = markdown.markdown(body, extensions=["nl2br", "extra"])

    return {
        "title": title,
        "date": date_str,
        "category": category,
        "original_url": original_url,
        "content": html_content,
        "filename": filepath,
    }


def generate_site():
    md_files = glob.glob(os.path.join(INPUT_DIR, "*.md"))
    if not md_files:
        print(f"[!] 在 '{INPUT_DIR}' 目錄下找不到任何 .md 檔案！")
        return

    articles = []
    for f in md_files:
        articles.append(parse_markdown_file(f))

    # 依日期由新到舊排序 (若無法解析日期則依檔名)
    articles.sort(key=lambda x: x["date"], reverse=True)

    # 統計分類數量
    categories_count = {}
    for a in articles:
        cat = a["category"]
        categories_count[cat] = categories_count.get(cat, 0) + 1

    categories_html = "".join(
        [
            f'<li>📁 <a href="#{cat}">{cat} ({count})</a></li>'
            for cat, count in categories_count.items()
        ]
    )

    # 組合所有文章 HTML
    articles_html = ""
    for a in articles:
        articles_html += f"""
        <article class="post">
          <div class="post-date">{a["date"]}</div>
          <h2 class="post-title"><a href="#">{a["title"]}</a></h2>
          <div class="post-share">分享：Facebook | Plurk | 即時通</div>
          <div class="post-content">
            {a["content"]}
          </div>
          <div class="post-footer">
            shaun0825 發表在 無名小站 (復刻) | <a href="#waline">給個回應(0)</a>
          </div>
        </article>
        """

    # 完整的無名小站模板
    full_html = f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>峽谷中的部落 - shaun0825 的無名小站復刻版</title>
  <link rel="stylesheet" href="https://unpkg.com/@waline/client@v3/dist/waline.css" />
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background-color: #e8ecf0;
      font-family: "Lucida Grande", "Segoe UI", Arial, "Microsoft JhengHei", sans-serif;
      color: #333;
      font-size: 13px;
      line-height: 1.7;
    }}
    a {{ color: #225588; text-decoration: none; }}
    a:hover {{ text-decoration: underline; color: #ff6600; }}

    #wretch-top-bar {{
      background: #333333;
      color: #fff;
      font-size: 12px;
      padding: 4px 15px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 2px solid #ff6600;
    }}
    #wretch-top-bar .logo {{ font-weight: bold; color: #ff9900; font-size: 14px; }}
    #wretch-top-bar a {{ color: #eee; margin: 0 5px; }}

    #container {{
      width: 960px;
      max-width: 96%;
      margin: 15px auto;
      background: #ffffff;
      border: 1px solid #c3d1df;
      box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }}

    #header {{
      padding: 35px 25px 20px;
      background: linear-gradient(to bottom, #f9fbfd, #eaf0f6);
      border-bottom: 1px solid #d0dbe5;
    }}
    #header h1 {{ font-size: 24px; color: #1a3a5c; margin-bottom: 6px; }}
    #header .description {{ font-size: 13px; color: #667788; font-style: italic; }}

    #main-wrapper {{
      display: flex;
      padding: 20px;
      gap: 20px;
    }}

    #sidebar {{
      width: 230px;
      flex-shrink: 0;
    }}
    .box {{
      border: 1px solid #dbe3eb;
      background: #fbfcfe;
      margin-bottom: 15px;
      border-radius: 4px;
      overflow: hidden;
    }}
    .box-title {{
      background: #e3ebf3;
      color: #2b4b6f;
      font-weight: bold;
      padding: 6px 10px;
      font-size: 12px;
      border-bottom: 1px solid #d0dbe5;
    }}
    .box-content {{ padding: 12px; font-size: 12px; }}
    .avatar-img {{
      width: 100%;
      height: 180px;
      background: #d8e2ec;
      display: flex;
      align-items: center;
      justify-content: center;
      color: #789;
      border-radius: 3px;
      margin-bottom: 8px;
    }}

    #article-area {{
      flex-grow: 1;
      min-width: 0;
    }}
    .post {{
      margin-bottom: 35px;
      padding-bottom: 25px;
      border-bottom: 1px dashed #cbd5e1;
    }}
    .post-date {{
      font-size: 12px;
      color: #8899aa;
      font-weight: bold;
      margin-bottom: 4px;
    }}
    .post-title {{
      font-size: 18px;
      color: #1e456e;
      margin-bottom: 10px;
    }}
    .post-share {{
      font-size: 11px;
      color: #778899;
      margin-bottom: 12px;
      background: #f4f7f9;
      padding: 4px 8px;
      display: inline-block;
      border-radius: 3px;
    }}
    .post-content {{
      font-size: 14px;
      color: #2d3748;
      margin-bottom: 15px;
      word-break: break-word;
    }}
    .post-content img {{
      max-width: 100%;
      height: auto;
      margin: 10px 0;
      border-radius: 4px;
      box-shadow: 0 1px 4px rgba(0,0,0,0.1);
    }}
    .post-footer {{
      font-size: 11px;
      color: #889;
      background: #f8fafc;
      padding: 6px 10px;
      border: 1px solid #edf2f7;
      text-align: right;
    }}

    #comment-section {{
      margin-top: 40px;
      padding-top: 20px;
      border-top: 2px solid #e2e8f0;
    }}

    @media (max-width: 768px) {{
      #main-wrapper {{ flex-direction: column; }}
      #sidebar {{ width: 100%; }}
    }}
  </style>
</head>
<body>

  <div id="wretch-top-bar">
    <div class="logo">WRETCH 無名小站 (復刻典藏版)</div>
    <div>
      <a href="#">Blog</a> | 
      <a href="#">Album</a> | 
      <a href="#comment-section">留言板</a> | 
      <a href="https://web.archive.org/web/20131226220807/http://www.wretch.cc/blog/shaun0825" target="_blank">時光機原址 ↗</a>
    </div>
  </div>

  <div id="container">
    <header id="header">
      <h1><a href="#">峽谷中的部落</a></h1>
      <div class="description">“沒有一顆心會因為追尋夢想而受傷”</div>
    </header>

    <div id="main-wrapper">
      <aside id="sidebar">
        <div class="box">
          <div class="box-title">個人名片</div>
          <div class="box-content">
            <div class="avatar-img">【經典大頭貼】</div>
            <p><strong>暱稱：</strong> Shaun</p>
            <p><strong>帳號：</strong> shaun0825</p>
            <p><strong>文章總數：</strong> {len(articles)} 篇</p>
          </div>
        </div>

        <div class="box">
          <div class="box-title">文章分類</div>
          <div class="box-content">
            <ul style="list-style: none; padding-left: 5px;">
              {categories_html}
            </ul>
          </div>
        </div>

        <div class="box">
          <div class="box-title">參訪人氣</div>
          <div class="box-content">
            <p>累積人氣：<span style="color:#225588; font-weight:bold;">39,943</span></p>
          </div>
        </div>
      </aside>

      <main id="article-area">
        {articles_html}

        <section id="comment-section">
          <h3 style="margin-bottom: 15px; color:#2b4b6f;">💬 訪客留言板</h3>
          <div id="waline"></div>
        </section>
      </main>
    </div>
  </div>

  <script type="module">
    import {{ init }} from 'https://unpkg.com/@waline/client@v3/dist/waline.js';
    init({{
      el: '#waline',
      serverURL: 'https://your-waline-instance.vercel.app',
      lang: 'zh-TW',
      placeholder: '留下當年的踩踩 / 灌水留言吧...',
      avatar: 'retro',
    }});
  </script>
</body>
</html>
"""

    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(full_html)

    print(f"=== 網站建置成功！ ===")
    print(f"已將 {len(articles)} 篇文章合成至: {os.path.abspath(OUTPUT_HTML)}")


if __name__ == "__main__":
    generate_site()
