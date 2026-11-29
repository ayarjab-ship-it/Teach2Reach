# -*- coding: utf-8 -*-
"""عرض العربية في Tkinter.

- ويندوز و macOS: النظام يشكّل الحروف بنفسه، نضيف فقط علامة الاتجاه RLM
  حتى تبقى علامات الترقيم في مكانها الصحيح.
- لينكس: مكتبة Tk لا تصل الحروف ولا تعكس الاتجاه، فنقوم بذلك هنا دون أي
  مكتبة خارجية.
"""

import re
import sys

RLM = "‏"
NEEDS_SHAPING = sys.platform.startswith("linux")

# الحرف: (منفصل، آخر، أول، وسط) - الحروف ذات الشكلين لا تتصل بما بعدها
_FORMS = {}


def _build_forms():
    code = 0xFE80
    counts = [1, 2, 2, 2, 2, 4, 2, 4, 2, 4, 4, 4, 4, 4, 2, 2, 2, 2, 4, 4,
              4, 4, 4, 4, 4, 4]  # من U+0621 إلى U+063A
    letters = list(range(0x0621, 0x063B))
    counts += [4, 4, 4, 4, 4, 4, 4, 2, 2, 4]  # من U+0641 إلى U+064A
    letters += list(range(0x0641, 0x064B))
    for letter, count in zip(letters, counts):
        _FORMS[chr(letter)] = [chr(code + i) for i in range(count)]
        code += count


_build_forms()

_LAM_ALEF = {"آ": "ﻵ", "أ": "ﻷ",
             "إ": "ﻹ", "ا": "ﻻ"}
_MIRROR = str.maketrans("()[]{}«»<>", ")(][}{»«><")


def _is_mark(char):
    return "ً" <= char <= "ٟ" or char == "ٰ"


def shape(text):
    """يحوّل الحروف إلى أشكالها المتصلة (بالترتيب المنطقي)."""
    chars = [c for c in text if not _is_mark(c)]  # التشكيل يُحذف على لينكس
    out, i, joined = [], 0, False
    while i < len(chars):
        char = chars[i]
        forms = _FORMS.get(char)
        following = chars[i + 1] if i + 1 < len(chars) else ""
        if char == "ل" and following in _LAM_ALEF:
            ligature = ord(_LAM_ALEF[following])
            out.append(chr(ligature + (1 if joined else 0)))
            joined, i = False, i + 2
            continue
        if forms is None:
            out.append(char)
            joined = False
        else:
            joins_prev = joined and len(forms) >= 2
            joins_next = len(forms) == 4 and len(_FORMS.get(following, "")) >= 2
            index = (3 if joins_next else 1) if joins_prev else (2 if joins_next else 0)
            out.append(forms[index])
            joined = joins_next
        i += 1
    return "".join(out)


def visual(line):
    """ترتيب بصري لسطر عربي: نعكسه مع إبقاء الأعداد والكلمات اللاتينية."""
    reversed_line = shape(line)[::-1].translate(_MIRROR)
    return re.sub(r"[0-9A-Za-z_]+(?:[ .,:/\\_-]+[0-9A-Za-z_]+)*",
                  lambda m: m.group(0)[::-1], reversed_line)


def display_line(line):
    if NEEDS_SHAPING:
        return visual(line)
    return RLM + line + RLM


def render(text, font=None, width=0):
    """يلف النص إلى أسطر لا تتجاوز العرض، ثم يجهّز كل سطر للعرض."""
    lines = []
    for paragraph in text.split("\n"):
        current = ""
        for word in paragraph.split():
            candidate = (current + " " + word).strip()
            if current and font is not None and width > 0 \
                    and font.measure(display_line(candidate)) > width:
                lines.append(current)
                current = word
            else:
                current = candidate
        lines.append(current)
    return "\n".join(display_line(line) for line in lines)
