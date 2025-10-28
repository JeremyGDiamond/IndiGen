import os
import shutil
import pypandoc
from datetime import datetime
import email.utils  # for RFC 2822 date formatting

# Define paths
POSTS_DIR = "posts"
OUTPUT_DIR = "deploy"
HEADER_FILE = "header.html"
FOOTER_FILE = "footer.html"
POSTS_FILE = os.path.join(OUTPUT_DIR, "posts.html")
RSS_FILE = "rss.xml"

# Make sure the output folders exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load header and footer
with open(HEADER_FILE, "r", encoding="utf-8") as f:
    header_html = f.read()

with open(FOOTER_FILE, "r", encoding="utf-8") as f:
    footer_html = f.read()

posts_html = []
posts_html.append("<main>")
posts_html.append('<div class="posts-list">')

# Store metadata for RSS
rss_items = []

for post_dir in sorted(os.listdir(POSTS_DIR)):
    full_post_dir = os.path.join(POSTS_DIR, post_dir)
    if not os.path.isdir(full_post_dir):
        continue

    # Split directory name: "YYYY,MM,DD:postname"
    if ":" not in post_dir:
        print(f"Skipping {post_dir}: no date prefix found.")
        continue

    delimindex = post_dir.find(":")
    date_part = post_dir[:delimindex]
    post_name = post_dir[delimindex + 1:]
    post_date = date_part.replace(",", "-")  # convert to "YYYY-MM-DD"

    md_path = os.path.join(full_post_dir, "post.md")
    desc_path = os.path.join(full_post_dir, "des.txt")
    img_path = os.path.join(full_post_dir, "thumb.jpg")

    if not os.path.exists(md_path):
        print(f"Skipping {post_dir}: no post.md file found.")
        continue

    print(f"Building post: {post_name}")

    # Convert Markdown → HTML body
    post_html_body = pypandoc.convert_file(md_path, "html", format="md")

    # Output filenames (flat structure)
    html_filename = f"{post_name}.html"
    html_output_path = os.path.join(OUTPUT_DIR, html_filename)
    img_output_path = os.path.join(OUTPUT_DIR, f"{post_name}.jpg")

    # Build full HTML document
    post_html = [
        "<!DOCTYPE html>",
        "<html>",
        "<head>",
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        f"<title>{post_name.replace('-', ' ').title()} — Derivative Thoughts</title>",
        '<link rel="stylesheet" href="/style.css">',
        "</head>",
        "<body>",
        header_html,
        "<main>",
        post_html_body,
        "</main>",
        footer_html,
        "</body>",
        "</html>",
    ]

    # Write post HTML
    with open(html_output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(post_html))

    # Copy thumbnail
    if os.path.exists(img_path):
        shutil.copy(img_path, img_output_path)

    # Load description
    description = ""
    if os.path.exists(desc_path):
        with open(desc_path, "r", encoding="utf-8") as f:
            description = f.read().strip()

    # Add entry to the index
    posts_html.append('<div class="post-card">')

    if os.path.exists(img_path):
        posts_html.append(
            f'<a href="{OUTPUT_DIR}/{html_filename}"><img src="{OUTPUT_DIR}/{os.path.basename(img_output_path)}" alt="{post_name}" class="thumbnail"></a>'
        )

    posts_html.append(f'<h3><a href="{OUTPUT_DIR}/{html_filename}">{post_name.replace("-", " ").title()}</a></h3>')

    if description:
        posts_html.append(f"<p>{description}</p>")

     
    #posts_html.append("<h2>|</h2>") # spacing for postcards

    posts_html.append("</div>")

    # Convert date for RSS (RFC 2822)
    try:
        pub_date = datetime.strptime(post_date, "%Y-%m-%d")
        pub_date_str = email.utils.format_datetime(pub_date)
        pub_date_str = pub_date_str.replace("-0000","GMT")
    except ValueError:
        pub_date_str = email.utils.format_datetime(datetime.utcnow())

    # Add post metadata for RSS
    rss_items.append({
        "title": post_name.replace("-", " ").title(),
        "link": f"https://derivativethoughts.neocities.org/deploy/{html_filename}",
        "description": description,
        "pubDate": pub_date_str,
        "guid": f"https://derivativethoughts.neocities.org/deploy/{html_filename}",
    })

# Finish posts page
posts_html.append("</div>")
posts_html.append("</main>")

with open(POSTS_FILE, "w", encoding="utf-8") as f:
    f.write("\n".join(posts_html))

print(f"Site built successfully in: {OUTPUT_DIR}")
build_date = email.utils.format_datetime(datetime.utcnow()).replace("-0000","GMT") 

# --- Build RSS Feed ---
rss_header = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="https://derivativethoughts.neocities.org">
<channel>
  <atom:link href="http://derivativethoughts.neocities.org/rss.xml" rel="self" type="application/rss+xml" />
  <title>Derivative Thoughts</title>
  <link>https://derivativethoughts.neocities.org/</link>
  <description>Updates from the blog of Jeremy Diamond</description>
  <language>en-us</language>
  <lastBuildDate>{build_date}</lastBuildDate>
"""

rss_footer = """</channel>
</rss>
"""

rss_entries = []
for item in reversed(rss_items):  # newest first
    rss_entries.append(f"""  <item>
    <title>{item['title']}</title>
    <link>{item['link']}</link>
    <guid isPermaLink=\"true\">{item['guid']}</guid>
    <pubDate>{item['pubDate']}</pubDate>
    <description><![CDATA[{item['description']}]]></description>
  </item>""")

rss_xml = rss_header + "\n".join(rss_entries) + "\n" + rss_footer

with open(RSS_FILE, "w", encoding="utf-8") as f:
    f.write(rss_xml)

print(f"RSS feed written to: {RSS_FILE}")

