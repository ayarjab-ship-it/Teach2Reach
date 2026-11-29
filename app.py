# -*- coding: utf-8 -*-
"""Teach2Reach - سابعة أساسي - مادة الرياضيات.   التشغيل: python app.py"""

import os
import re
import sqlite3
import sys
import traceback
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import tkinter as tk
    from tkinter import font as tkfont
    from tkinter import messagebox
except ImportError:
    sys.exit("Tkinter is missing. Windows/macOS: reinstall Python from python.org "
             "with 'tcl/tk'. Linux: sudo apt install python3-tk")

import adaptive_engine
import arabic_text
import media_manager
from database import Database

BG, CARD, INK = "#F3F6FA", "#FFFFFF", "#1B2A3A"
BLUE, GREEN, ORANGE, GREY, RED = "#1F4E79", "#1E7B45", "#9A5B00", "#52606D", "#A32020"
PURPLE = "#5B2C83"
LEVEL_COLORS = {"none": GREY, "learning": ORANGE, "mastered": GREEN}
TONES = {"info": (BLUE, "#E7F0FA"), "ok": (GREEN, "#E5F5EB"),
         "warn": (ORANGE, "#FFF4DD"), "error": (RED, "#FDEAEA")}
ORDINALS = adaptive_engine.ORDINALS

RELATIONS = {
    "parallel": {"متوازيان", "متوازيين", "متوازي", "موازي", "متوازيه",
                 "يتوازيان", "التوازي", "∥", "//"},
    "perpendicular": {"متعامدان", "متعامدين", "متعامد", "عمودي", "عموديان",
                      "يتعامدان", "التعامد", "⊥"},
}


# ---------------------------------------------------------------- التحقق
def normalize_arabic(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if unicodedata.category(c) not in ("Mn", "Cf")
                   and c != "ـ")
    text = text.translate(str.maketrans("أإآىة", "ااايه"))
    return " ".join(text.strip(" .،؛!؟\t").split())


def parse_number(text):
    """عدد طبيعي (أرقام عربية أو لاتينية، مع وحدة اختيارية). وإلا None."""
    text = "".join(c for c in text.strip() if unicodedata.category(c) != "Cf")
    text = re.sub(r"\s*(cm|صم|صنتيمترا?|سم)\s*\.?$", "", text, flags=re.IGNORECASE)
    text = text.strip(" .=")
    if not re.fullmatch(r"\d+|\d{1,3}(?:[   ]\d{3})+", text):
        return None
    digits = re.sub(r"\D", "", text)
    if len(digits) > 12:
        return None
    return int(digits)


def _diagnose(exercise, value, retry):
    """محقق الأخطاء: يعيد (الرسالة، رمز الخطأ)؛ أي عطل فيه لا يمنع رسالة الخطأ العادية."""
    try:
        code, message = adaptive_engine.diagnose(exercise, value)
        return message, code
    except Exception:
        traceback.print_exc()
        return exercise.get("mistakes", {}).get(str(value), retry), "other"


def evaluate(exercise, raw):
    """يعيد (الحالة، الرسالة، رمز الخطأ). الحالة: empty أو invalid أو wrong أو correct."""
    if not raw.strip():
        return "empty", "اكتب إجابتك في خانة الإجابة أولا، ثم اضغط على زر التحقق.", ""
    retry = "إجابة غير صحيحة. حاول مرة أخرى، ويمكنك الاستعانة بالتلميح."
    if exercise["answer_type"] == "number":
        value = parse_number(raw)
        if value is None:
            return "invalid", "اكتب النتيجة النهائية في صورة عدد صحيح طبيعي فقط.", ""
        if value == int(exercise["answer"]):
            return "correct", "أحسنت! إجابتك صحيحة.", ""
        return ("wrong",) + _diagnose(exercise, value, retry)
    word = normalize_arabic(raw)
    word = re.sub(r"^(هما|انهما|المستقيمان) ", "", word)
    for relation, words in RELATIONS.items():
        if word in {normalize_arabic(w) for w in words}:
            if relation == exercise["answer"]:
                return "correct", "أحسنت! إجابتك صحيحة.", ""
            return ("wrong",) + _diagnose(exercise, relation, retry)
    return "invalid", "أجب بكلمة واحدة: متوازيان أو متعامدان.", ""


def check_answer(exercise, raw):
    """يعيد (الحالة، الرسالة) كما كان سابقا."""
    status, message, _ = evaluate(exercise, raw)
    return status, message


# ---------------------------------------------------------------- الواجهة
class Teach2ReachApp:
    def __init__(self, root, db=None):
        self.root = root
        self.db = db or Database()
        self.screen = 1
        self.chapter = None
        self.progress = {}      # حالة الجلسة؛ التقدم الدائم (مجهول الهوية) في SQLite
        self.exercise = None    # التمرين المعروض (أصلي أو تمرين تحقق)
        self.number = 1         # رقم التمرين الأصلي
        self.is_transfer = False
        self.t_state = None
        self.last_sig = ""
        self.wrapped = []       # (عنصر، نص منطقي، هامش)
        self.buttons = {}
        self.entry = None
        self.status = None
        self.panels = {}

        root.title("Teach2Reach")
        root.geometry("900x700")
        root.minsize(640, 480)
        root.configure(bg=BG)
        root.report_callback_exception = self._report_error
        root.protocol("WM_DELETE_WINDOW", self.quit)

        self.family = self._pick_font()
        self.fonts = {
            "title": tkfont.Font(family=self.family, size=20, weight="bold"),
            "head": tkfont.Font(family=self.family, size=15, weight="bold"),
            "body": tkfont.Font(family=self.family, size=14),
            "math": tkfont.Font(family=self.family, size=16),
            "button": tkfont.Font(family=self.family, size=13, weight="bold"),
        }
        self._build_shell()
        self.show_home()
        if self.db.warning:
            self.set_status(self.db.warning, "warn")

    def _pick_font(self):
        available = set(tkfont.families(self.root))
        for name in ("Segoe UI", "Tahoma", "Arial", "DejaVu Sans"):
            if name in available:
                return name
        return "TkDefaultFont"

    def _build_shell(self):
        self.nav = tk.Frame(self.root, bg=BLUE, padx=10, pady=8)
        self.nav.pack(side="top", fill="x")
        holder = tk.Frame(self.root, bg=BG)
        holder.pack(side="top", fill="both", expand=True)
        self.canvas = tk.Canvas(holder, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(holder, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="left", fill="y")
        self.canvas.pack(side="right", fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=BG, padx=24, pady=16)
        self.body_id = self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_resize)
        self.root.bind_all("<MouseWheel>", self._on_wheel)
        self.root.bind_all("<Button-4>", self._on_wheel)
        self.root.bind_all("<Button-5>", self._on_wheel)

    def _on_resize(self, event):
        self.canvas.itemconfigure(self.body_id, width=event.width)
        self._rewrap(event.width)

    def _rewrap(self, canvas_width=None):
        width = canvas_width or self._width()
        for widget, text, margin in self.wrapped:
            widget.configure(text=arabic_text.render(
                text, tkfont.nametofont(str(widget.cget("font"))), width - margin))

    def _width(self):
        width = self.canvas.winfo_width()
        return width if width > 1 else 880   # قبل ظهور النافذة

    def _on_wheel(self, event):
        if self.body.winfo_reqheight() <= self.canvas.winfo_height():
            return
        up = event.num == 4 or event.delta > 0
        self.canvas.yview_scroll(-3 if up else 3, "units")

    # ------------------------------------------------------ أدوات البناء
    def safe(self, callback):
        """كل زر يمر من هنا: أي خطأ يظهر برسالة عربية ولا يوقف التطبيق."""
        def wrapper(*_event):
            try:
                callback()
            except Exception:
                self._report_error(*sys.exc_info())
        return wrapper

    def _report_error(self, kind, value, trace):
        traceback.print_exception(kind, value, trace)
        message = "حدث خطأ غير متوقع. اضغط على زر الصفحة الرئيسية ثم أعد المحاولة."
        try:
            self.set_status(message, "error")
        except Exception:
            messagebox.showerror("Teach2Reach", arabic_text.render(message))

    def button(self, parent, key, text, command, color=BLUE):
        widget = tk.Button(
            parent, text=arabic_text.render(text), command=self.safe(command),
            font=self.fonts["button"], bg=color, fg="white",
            activebackground=INK, activeforeground="white", relief="flat",
            padx=16, pady=6, cursor="hand2", highlightthickness=2,
            highlightbackground=parent.cget("bg"))
        self.buttons[key] = widget
        return widget

    def label(self, parent, text, style="body", color=INK, margin=110, anchor="e"):
        widget = tk.Label(parent, font=self.fonts[style], fg=color,
                          bg=parent.cget("bg"), anchor=anchor,
                          justify="center" if anchor == "center" else "right")
        widget.pack(fill="x", pady=3)
        self.wrapped.append((widget, text, margin))
        widget.configure(text=arabic_text.render(
            text, self.fonts[style], self._width() - margin))
        return widget

    def blocks(self, parent, blocks):
        for kind, text in blocks:
            if kind == "h":
                self.label(parent, text, "head", BLUE)
            elif kind == "m":
                tk.Label(parent, text=text, font=self.fonts["math"], fg=INK,
                         bg="#EEF2F7", padx=12, pady=4).pack(anchor="center", pady=3)
            else:
                self.label(parent, text)

    def card(self, parent=None):
        frame = tk.Frame(parent or self.body, bg=CARD, padx=20, pady=14,
                         highlightbackground="#D5DEE8", highlightthickness=1)
        frame.pack(fill="x", pady=7)
        return frame

    def row(self, parent):
        frame = tk.Frame(parent, bg=parent.cget("bg"))
        frame.pack(fill="x", pady=6)
        return frame

    def set_status(self, text, tone="info"):
        if self.status is None or not self.status.winfo_exists():
            raise RuntimeError("no status area")
        color, background = TONES[tone]
        self.wrapped = [w for w in self.wrapped if w[0] is not self.status]
        self.wrapped.append((self.status, text, 90))
        self.status.configure(fg=color, bg=background)
        self._rewrap()
        self.status.pack(fill="x", ipady=8)
        self._scroll_to(self.status)

    def _scroll_to(self, widget):
        self.root.update_idletasks()
        total = max(self.body.winfo_reqheight(), 1)
        visible = self.canvas.winfo_height()
        top = widget.winfo_rooty() - self.body.winfo_rooty()
        bottom = top + widget.winfo_reqheight()
        if bottom > self.canvas.canvasy(0) + visible:
            self.canvas.yview_moveto(max(0, min(top, bottom - visible + 16)) / total)

    def _new_screen(self, number):
        self.screen = number
        for frame in (self.nav, self.body):
            for child in frame.winfo_children():
                child.destroy()
        self.wrapped, self.buttons, self.panels = [], {}, {}
        self.entry = None
        self._build_nav()
        self.canvas.yview_moveto(0)

    def _build_nav(self):
        n = self.screen
        if n > 1:
            self.button(self.nav, "back", "رجوع", self.go_back, GREY).pack(side="right", padx=4)
            self.button(self.nav, "home", "الصفحة الرئيسية", self.show_home,
                        GREY).pack(side="right", padx=4)
        if 1 < n < 6:
            self.button(self.nav, "next", "التالي", self.go_next, GREEN).pack(side="left", padx=4)
        tk.Label(self.nav, text="Teach2Reach", font=self.fonts["head"],
                 bg=BLUE, fg="white").pack(side="left" if n in (1, 6, 7, 8) else "top", padx=8)

    def _add_status(self, parent):
        holder = self.row(parent)       # يحجز موضع الرسالة داخل الصفحة
        tk.Frame(holder, bg=holder.cget("bg"), height=1).pack()
        self.status = tk.Label(holder, font=self.fonts["body"], anchor="e",
                               justify="right", padx=12)

    # ------------------------------------------------------ التنقل
    def go_back(self):
        if self.screen == 2:
            self.show_home()
        elif self.screen == 3:
            self.show_lesson(self.chapter["id"])
        elif self.screen in (4, 5, 6):
            self.show_exercise(self.screen - 3)
        elif self.screen == 7:
            self.show_exercise(self.number)
        elif self.screen == 8:
            self.show_home()

    def go_next(self):
        if self.screen == 2:
            self.show_exercise(1)
        elif self.screen in (3, 4):
            self.show_exercise(self.screen - 1)
        elif self.screen == 5:
            self.finish_lesson()

    def _db(self, method, *args, default=None):
        """قراءة/كتابة التقدم لا توقف التمرين إن تعذّرت (قرص ممتلئ، قفل...)."""
        try:
            return method(*args)
        except sqlite3.Error:
            traceback.print_exc()
            return default

    def _save(self, number, **changes):
        cid = self.chapter["id"]
        self._db(lambda: self.db.save_progress(cid, number, **changes))

    @staticmethod
    def _fresh_state(**values):
        state = {"attempted": False, "solved": False, "hints": 0, "corrected": False,
                 "answer": "", "error": "", "focus": {}}
        state.update(values)
        return state

    def state(self, number):
        """حالة التمرين في الجلسة، تُملأ عند أول طلب من التقدم المحفوظ."""
        key = (self.chapter["id"], number)
        if key not in self.progress:
            row = self._db(self.db.get_progress, *key,
                           default=Database.blank_progress(*key))
            self.progress[key] = self._fresh_state(
                attempted=row["attempts"] > 0, solved=bool(row["solved"]),
                hints=row["hints_used"], error=row["last_error_type"])
        return self.progress[key]

    def cur(self):
        return self.t_state if self.is_transfer else self.state(self.number)

    # ------------------------------------------------------ النافذة 1
    def show_home(self):
        chapters = self.db.chapters()
        self._new_screen(1)
        self.chapter = None
        self.label(self.body, "سابعا أساسي - مادة الرياضيات", "title", BLUE, anchor="center")
        self.label(self.body, "اختر المحور الذي تريد دراسته:", anchor="center")
        colors = (BLUE, GREEN, ORANGE)
        for chapter, color in zip(chapters, colors):
            card = self.card()
            self.button(card, "chapter%d" % chapter["id"], chapter["title"],
                        lambda cid=chapter["id"]: self.show_lesson(cid),
                        color).pack(fill="x", ipady=14)
        card = self.card()
        self.button(card, "dashboard", "لوحة متابعة التقدم (Progress)",
                    self.show_dashboard, PURPLE).pack(fill="x", ipady=10)
        self._add_status(self.body)
        self.button(self.body, "quit", "إغلاق التطبيق", self.quit, GREY).pack(pady=14)

    # ------------------------------------------------------ النافذة 2
    def show_lesson(self, chapter_id):
        chapter = self.db.chapter(chapter_id)
        self._new_screen(2)
        self.chapter = chapter
        self.label(self.body, chapter["title"], "title", BLUE, anchor="center")
        actions = self.row(self.body)
        self.button(actions, "start", "ابدأ التمارين",
                    lambda: self.show_exercise(1), GREEN).pack(side="right", padx=4)
        self.button(actions, "video", "فيديو شرح",
                    self.play_video).pack(side="right", padx=4)
        self._add_status(self.body)
        card = self.card()
        self.label(card, "التعريف", "title", BLUE)
        self.blocks(card, chapter["definition"])
        self.button(self.body, "start_bottom", "ابدأ التمارين",
                    lambda: self.show_exercise(1), GREEN).pack(anchor="e", pady=10)

    # ------------------------------------------------------ الفيديو
    def play_video(self):
        """يفتح فيديو المحور المحلي في Chrome، دون إنترنت."""
        name = self.chapter["video_file"]
        if media_manager.find_local_video(name) is None:
            self._video_failed(name)
            return
        try:
            opened = media_manager.open_page(media_manager.write_player_page(name))
        except OSError:
            traceback.print_exc()
            self._video_failed(name)
            return
        if opened == "chrome":
            self.set_status("تم فتح الفيديو في متصفح Chrome. "
                            "أغلق صفحة الفيديو للرجوع إلى التطبيق.", "ok")
        else:
            self.set_status("لم نجد متصفح Chrome، فتم فتح الفيديو في المتصفح "
                            "الافتراضي للجهاز.", "warn")

    def _video_failed(self, name):
        self.set_status(
            "تعذّر تشغيل الفيديو على هذا الجهاز. اتبع الخطوات:\n"
            "أولا: تأكد من فك ضغط المجلد كاملا قبل تشغيل التطبيق.\n"
            "ثانيا: تأكد من وجود هذا الملف في مجلد الوسائط:\n"
            + name + "\n"
            "ثالثا: تأكد من تثبيت متصفح Chrome ثم أعد المحاولة.\n"
            "في الأثناء يمكنك مراجعة التعريف والمثال في هذه الصفحة.", "error")

    # ------------------------------------------------------ النوافذ 3 و 4 و 5
    def show_exercise(self, number):
        exercise = self.db.exercise(self.chapter["id"], number)
        self.is_transfer = False
        self.exercise = exercise
        self.number = number
        self._new_screen(number + 2)
        self._build_exercise(ORDINALS[number])
        self._draw_transfer_panel()
        if self.cur()["solved"]:
            self.set_status("لقد أجبت عن هذا التمرين إجابة صحيحة. اضغط على زر التالي "
                            "للمتابعة، أو اختبر فهمك بتمرين تحقق.", "ok")
        self.canvas.yview_moveto(0)
        self.entry.focus_set()

    def _build_exercise(self, title, intro=None):
        """بناء مشترك لنافذة التمرين الأصلي ونافذة تمرين التحقق."""
        state = self.cur()
        self.label(self.body, title, "title", BLUE, anchor="center")
        self.label(self.body, self.chapter["title"], color=GREY, anchor="center")
        if intro:
            self.label(self.body, intro, color=PURPLE, anchor="center")

        question = self.card()
        self.label(question, "السؤال", "head", BLUE)
        self.blocks(question, self.exercise["question"])

        answer = self.card()
        self.label(answer, "خانة الإجابة", "head", BLUE)
        line = self.row(answer)
        self.entry = tk.Entry(line, font=self.fonts["math"], justify="right", width=22,
                              relief="solid", bd=1)
        self.entry.pack(side="right", ipady=5, padx=4)
        self.entry.insert(0, state["answer"])
        self.entry.bind("<Return>", self.safe(self.verify))
        self.entry.bind("<KP_Enter>", self.safe(self.verify))
        self.button(line, "check", "تحقق من الإجابة", self.verify,
                    GREEN).pack(side="right", padx=4)
        self._add_status(answer)

        self.panels["transfer"] = tk.Frame(self.body, bg=BG)
        self.panels["transfer"].pack(fill="x")

        helpers = self.row(self.body)
        self.button(helpers, "hint", "التلميح", self.show_hint,
                    ORANGE).pack(side="right", padx=4)
        self.button(helpers, "correction", "الإصلاح المفصل",
                    self.show_correction).pack(side="right", padx=4)
        for key in ("hint", "correction"):
            self.panels[key] = tk.Frame(self.body, bg=BG)
            self.panels[key].pack(fill="x")

        self._draw_hints()
        if state["corrected"]:
            self._draw_correction()

    def verify(self):
        state = self.cur()
        raw = self.entry.get()
        result, message, error = evaluate(self.exercise, raw)
        state["answer"] = raw
        if result in ("wrong", "correct"):
            state["attempted"] = True
            self._record(result == "correct", error)
        if result == "correct":
            state["solved"], state["error"] = True, ""
            self._draw_transfer_panel()
            if self.is_transfer:
                message += " نجحت في تمرين جديد على نفس المهارة."
            else:
                message += " اضغط على زر التالي للمتابعة، أو اختبر فهمك بتمرين تحقق."
            self.set_status(message, "ok")
        else:
            state["solved"] = False
            if result == "wrong":
                state["error"] = error
            self.set_status(message, "error" if result == "wrong" else "warn")

    def _record(self, correct, error):
        """يحفظ نتيجة محاولة صحيحة أو خاطئة في SQLite (قبل تحديث حالة الجلسة)."""
        cid, number, state = self.chapter["id"], self.number, self.cur()
        row = self._db(self.db.get_progress, cid, number,
                       default=Database.blank_progress(cid, number))
        changes = {"last_error_type": "" if correct else error}
        if self.is_transfer:
            if correct and not state["solved"]:
                changes["transfer_solved"] = row["transfer_solved"] + 1
        else:
            if not row["solved"]:       # المحاولات والتلميحات تُحتسب حتى أول نجاح
                changes["attempts"] = row["attempts"] + 1
                changes["hints_used"] = max(row["hints_used"], state["hints"])
            if correct:
                changes["solved"] = 1
        self._save(number, **changes)

    def show_hint(self):
        state = self.cur()
        if state["hints"] >= len(self.exercise["hints"]):
            self.set_status("لقد ظهرت كل التلميحات. جرّب أن تكتب إجابتك الآن.", "info")
            return
        focus = adaptive_engine.pick_focus(state["error"], set(state["focus"].values()))
        if focus:       # أول تلميح بعد خطأ معروف يعالج هذا الخطأ تحديدا
            state["focus"][state["hints"]] = focus
        state["hints"] += 1
        if not self.is_transfer:
            row = self._db(self.db.get_progress, self.chapter["id"], self.number,
                           default=Database.blank_progress(self.chapter["id"], self.number))
            if not row["solved"] and state["hints"] > row["hints_used"]:
                self._save(self.number, hints_used=state["hints"])
        self._draw_hints()
        self._scroll_to(self.panels["hint"])

    def _draw_hints(self):
        panel = self.panels["hint"]
        self._clear(panel)
        state = self.cur()
        names = ("التلميح الأول", "التلميح الثاني", "التلميح الثالث")
        for index in range(min(state["hints"], len(self.exercise["hints"]), len(names))):
            card = self.card(panel)
            self.label(card, names[index], "head", ORANGE)
            self.blocks(card, adaptive_engine.hint_blocks(
                self.exercise, index, state["focus"].get(index, "")))

    def show_correction(self):
        state = self.cur()
        if not state["attempted"]:
            self.set_status("الإصلاح المفصل مقفل حاليا. اكتب محاولتك واضغط على زر التحقق "
                            "أولا، ويمكنك الاستعانة بالتلميح.", "warn")
            return
        state["corrected"] = True
        self._draw_correction()
        self._draw_transfer_panel()
        self._scroll_to(self.panels["correction"])

    def _draw_correction(self):
        panel = self.panels["correction"]
        self._clear(panel)
        card = self.card(panel)
        self.label(card, "الإصلاح المفصل", "head", GREEN)
        self.blocks(card, self.exercise["correction"])

    def _clear(self, panel):
        for child in panel.winfo_children():
            child.destroy()
        self.wrapped = [w for w in self.wrapped if w[0].winfo_exists()]

    # ------------------------------------------------------ النافذة 7: تمرين تحقق
    def _draw_transfer_panel(self):
        """زر «تمرين تحقق» بعد الحل أو بعد الإصلاح المفصل (وأزرار المتابعة بعد النجاح فيه)."""
        panel = self.panels["transfer"]
        self._clear(panel)
        state = self.cur()
        if self.is_transfer:
            if state["solved"]:
                card = self.card(panel)
                self.label(card, "أحسنت! أثبتّ أنك تفهم المهارة وليس التمرين الأصلي فقط.",
                           "head", GREEN)
                self.button(card, "again", "تمرين تحقق جديد", self.show_transfer,
                            PURPLE).pack(fill="x", ipady=8, pady=4)
                self.button(card, "origin", "العودة إلى التمرين",
                            lambda: self.show_exercise(self.number),
                            GREY).pack(fill="x", ipady=4, pady=4)
        elif state["solved"] or state["corrected"]:
            card = self.card(panel)
            self.label(card, "هل فهمت المهارة حقا؟ جرّب تمرينا جديدا على نفس الفكرة "
                             "بأعداد مختلفة.", "head", PURPLE)
            self.button(card, "transfer", "تمرين تحقق (Transfer)", self.show_transfer,
                        PURPLE).pack(fill="x", ipady=12, pady=4)

    def show_transfer(self):
        """يولّد تمرينا جديدا متماثل البنية مع التمرين الحالي ويعرضه."""
        cid = self.chapter["id"]
        exercise = adaptive_engine.generate_transfer(
            cid, self.number, avoid=(self.last_sig,))
        self.last_sig = exercise["sig"]
        self.exercise, self.is_transfer = exercise, True
        self.t_state = self._fresh_state()
        self._new_screen(7)
        self._build_exercise(
            "تمرين تحقق: " + ORDINALS[self.number],
            "تمرين جديد على نفس المهارة. إن نجحت فيه فأنت تفهم الدرس حقا.")
        self.canvas.yview_moveto(0)
        self.entry.focus_set()

    # ------------------------------------------------------ النافذة 6
    def finish_lesson(self):
        missing = [n for n in (1, 2, 3) if not self.state(n)["solved"]]
        if missing:
            names = "، ".join(ORDINALS[n] for n in missing)
            self.set_status("لإتمام الدرس، أجب إجابة صحيحة عن: " + names, "warn")
            if self.number == missing[0]:
                return
            self.buttons.get("goto") and self.buttons["goto"].destroy()
            self.button(self.body, "goto", "الذهاب إلى " + ORDINALS[missing[0]],
                        lambda: self.show_exercise(missing[0]),
                        ORANGE).pack(anchor="e", pady=6)
            self._scroll_to(self.buttons["goto"])
            return
        self.show_done()

    def show_done(self):
        self._new_screen(6)
        self.label(self.body, "تهانينا لقد نجحت في فهم هذا الدرس", "title", GREEN,
                   anchor="center").pack_configure(pady=(50, 10))
        self.label(self.body, self.chapter["title"], "head", BLUE, anchor="center")
        self.label(self.body, "أجبت عن التمارين الثلاثة إجابة صحيحة.", anchor="center")
        self.button(self.body, "main", "العودة إلى المحاور", self.show_home).pack(pady=(24, 8))
        self.button(self.body, "repeat", "إعادة التمارين", self.repeat_exercises,
                    ORANGE).pack(pady=8)
        self._add_status(self.body)

    def repeat_exercises(self):
        for number in (1, 2, 3):
            self.progress[(self.chapter["id"], number)] = self._fresh_state()
        self.show_exercise(1)

    # ------------------------------------------------------ النافذة 8: لوحة المتابعة
    def _squares(self, parent, caption, flags, color):
        line = self.row(parent)
        tk.Label(line, text=arabic_text.render(caption), font=self.fonts["body"],
                 fg=INK, bg=line.cget("bg")).pack(side="right", padx=8)
        for done in flags:
            tk.Frame(line, width=26, height=26,
                     bg=color if done else "#D5DEE8").pack(side="right", padx=3)

    def _recommendation(self):
        titles = {c["id"]: c["title"] for c in self.db.chapters()}
        return adaptive_engine.recommend(self.db.all_stats(), titles)

    def show_dashboard(self):
        chapters = self.db.chapters()
        stats = {s["chapter_id"]: s for s in self.db.all_stats()}
        recommendation = self._recommendation()
        self._new_screen(8)
        self.label(self.body, "لوحة متابعة التقدم", "title", BLUE, anchor="center")
        self.label(self.body, "هنا ترى مستواك في كل محور وما يستحق التدرب عليه الآن.",
                   color=GREY, anchor="center")
        self._add_status(self.body)

        card = self.card()
        self.label(card, "النشاط الموصى به", "head", PURPLE)
        self.label(card, recommendation["text"])
        if recommendation["action"] != "done":
            self.button(card, "recommend", "ابدأ النشاط الموصى به",
                        self.launch_recommended, GREEN).pack(fill="x", ipady=10, pady=4)

        for chapter in chapters:
            data = stats[chapter["id"]]
            mastery = adaptive_engine.chapter_mastery(data)
            card = self.card()
            self.label(card, chapter["title"], "head", BLUE)
            badge = self.label(card, mastery["label"], "head", "white", anchor="center")
            badge.configure(bg=LEVEL_COLORS[mastery["level"]], pady=4)
            self._squares(card, "التمارين:", [r["solved"] for r in data["rows"]], GREEN)
            self._squares(card, "التحقق:", [r["transfer_solved"] for r in data["rows"]], PURPLE)
            for reason in mastery["reasons"]:
                self.label(card, reason, color=GREY)
            for alert in adaptive_engine.recurring_mistakes(data):
                note = self.label(card, "تنبيه: يبدو أن هذا الخطأ يتكرر: %s. %s" % (
                    alert["label"], alert["advice"]), color=ORANGE)
                note.configure(bg=TONES["warn"][1], padx=10, pady=6)

    def launch_recommended(self):
        """يفتح التمرين أو تمرين التحقق الذي يوصي به المحرك (يُحسب من جديد عند الضغط)."""
        step = self._recommendation()
        if step["action"] == "done":
            self.set_status(step["text"], "ok")
            return
        self.chapter = self.db.chapter(step["chapter_id"])
        self.number = step["number"]
        if step["action"] == "transfer":
            self.show_transfer()
        else:
            self.show_exercise(step["number"])

    def quit(self):
        try:
            self.db.close()
        finally:
            self.root.destroy()


def main():
    try:
        root = tk.Tk()
    except tk.TclError as error:
        sys.exit("Cannot open a window (no display?): %s" % error)
    try:
        Teach2ReachApp(root)
    except Exception:
        traceback.print_exc()
        messagebox.showerror("Teach2Reach", arabic_text.render(
            "تعذّر تشغيل التطبيق. تأكد من وجود كل الملفات في نفس المجلد ثم أعد المحاولة."))
        root.destroy()
        sys.exit(1)
    root.mainloop()


if __name__ == "__main__":
    main()
