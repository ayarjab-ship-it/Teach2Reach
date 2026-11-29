# -*- coding: utf-8 -*-
"""تشغيل فيديوهات المحاور المحلية (media/*.mp4) في متصفح Chrome دون إنترنت.

لكل فيديو صفحة صغيرة في media/ تفتح من القرص مباشرة. لا يُحمَّل أي شيء من
الإنترنت، ولا تُعدَّل ملفات الفيديو.
"""

import html
import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import quote

from seed_data import CHAPTERS

APP_DIR = os.path.dirname(os.path.abspath(__file__))
MEDIA_DIR = os.path.join(APP_DIR, "media")

PAGE = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  body {{ margin: 0; padding: 16px; background: #F3F6FA; color: #1B2A3A;
         font-family: "Segoe UI", Tahoma, Arial, sans-serif; text-align: center; }}
  h1 {{ color: #1F4E79; font-size: 24px; }}
  video {{ width: 100%; max-width: 960px; max-height: 75vh; background: black; }}
  p {{ font-size: 18px; }}
  #error {{ display: none; background: #FDEAEA; color: #A32020; padding: 12px; }}
</style>
</head>
<body>
<h1>{title}</h1>
<video id="video" src="{source}" controls autoplay playsinline preload="auto"></video>
<p>إذا لم يبدأ الفيديو تلقائيا، اضغط على زر التشغيل. للرجوع إلى التمارين أغلق هذه الصفحة.</p>
<div id="error">
  <p>تعذّر تشغيل الفيديو. اتبع الخطوات:</p>
  <p>أولا: تأكد من فك ضغط المجلد كاملا قبل تشغيل التطبيق.</p>
  <p>ثانيا: تأكد من وجود هذا الملف في مجلد الوسائط: <bdi dir="ltr">{name}</bdi></p>
  <p>ثالثا: أغلق هذه الصفحة واضغط من جديد على زر فيديو شرح.</p>
</div>
<script>
  var video = document.getElementById("video");
  video.addEventListener("error", function () {{
    document.getElementById("error").style.display = "block";
  }});
</script>
</body>
</html>
"""


def find_local_video(name, media_dir=MEDIA_DIR):
    """يعيد مسار ملف MP4 صالح الترويسة، أو None."""
    path = os.path.join(media_dir, name)
    try:
        with open(path, "rb") as handle:
            return path if handle.read(12)[4:8] == b"ftyp" else None
    except OSError:
        return None


def write_player_page(name, media_dir=MEDIA_DIR):
    """ينشئ صفحة العرض بجانب الفيديو ويعيد مسارها. يرمي OSError عند الفشل."""
    title = next((c["title"] for c in CHAPTERS if c["video_file"] == name), name)
    page = os.path.join(media_dir, os.path.splitext(name)[0] + ".html")
    content = PAGE.format(title=html.escape(title), source=quote(name),
                          name=html.escape(name))
    try:
        with open(page, encoding="utf-8") as handle:
            if handle.read() == content:
                return page
    except (OSError, UnicodeError):
        pass
    with open(page, "w", encoding="utf-8") as handle:
        handle.write(content)
    return page


def find_chrome():
    """مسار Google Chrome (أو Chromium) إن وُجد، وإلا None."""
    candidates = []
    if sys.platform.startswith("win"):
        try:
            import winreg
            key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
            for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                try:
                    candidates.append(winreg.QueryValue(root, key))
                except OSError:
                    pass
        except ImportError:
            pass
        for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(variable)
            if base:
                candidates.append(os.path.join(
                    base, "Google", "Chrome", "Application", "chrome.exe"))
    elif sys.platform == "darwin":
        candidates.append("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    else:
        for command in ("google-chrome", "google-chrome-stable",
                        "chromium", "chromium-browser"):
            candidates.append(shutil.which(command))
    for path in candidates:
        if path and os.path.isfile(path.strip('"')):
            return path.strip('"')
    return None


def open_page(page):
    """يفتح الصفحة في Chrome، وإلا في المتصفح الافتراضي.

    يعيد "chrome" أو "browser"، ويرمي OSError إذا تعذّر الفتح.
    """
    page = os.path.abspath(page)
    address = Path(page).as_uri()
    chrome = find_chrome()
    if chrome:
        try:
            subprocess.Popen([chrome, address], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "chrome"
        except OSError:
            pass              # نجرب المتصفح الافتراضي
    if sys.platform.startswith("win"):
        os.startfile(page)    # type: ignore[attr-defined]
    elif not webbrowser.open(address, new=2):
        raise OSError("no browser could open the page")
    return "browser"
