# -*- coding: utf-8 -*-
"""قاعدة بيانات SQLite: المحتوى + تقدّم محلي مجهول الهوية.

جدول progress أرقام وأعلام فقط (بلا اسم ولا أي بيانات شخصية). المحتوى يُحدَّث
عند كل تشغيل دون المساس بهذا الجدول.
"""

import json
import os
import sqlite3
from datetime import datetime

from seed_data import CHAPTERS

DB_NAME = "teach2reach_math.db"
APP_DIR = os.path.dirname(os.path.abspath(__file__))

SCHEMA = """
CREATE TABLE IF NOT EXISTS chapters (
    id          INTEGER PRIMARY KEY,
    title       TEXT NOT NULL,
    definition  TEXT NOT NULL,
    youtube_url TEXT NOT NULL,
    video_file  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS exercises (
    chapter_id  INTEGER NOT NULL REFERENCES chapters(id),
    number      INTEGER NOT NULL,
    question    TEXT NOT NULL,
    answer_type TEXT NOT NULL,
    answer      TEXT NOT NULL,
    mistakes    TEXT NOT NULL,
    hints       TEXT NOT NULL,
    correction  TEXT NOT NULL,
    PRIMARY KEY (chapter_id, number)
);
CREATE TABLE IF NOT EXISTS progress (
    chapter_id      INTEGER NOT NULL,
    exercise_num    INTEGER NOT NULL,
    attempts        INTEGER NOT NULL DEFAULT 0,
    solved          INTEGER NOT NULL DEFAULT 0,
    hints_used      INTEGER NOT NULL DEFAULT 0,
    transfer_solved INTEGER NOT NULL DEFAULT 0,
    last_error_type TEXT NOT NULL DEFAULT '',
    updated_at      TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (chapter_id, exercise_num)
);
"""
PROGRESS_FIELDS = ("attempts", "solved", "hints_used", "transfer_solved",
                   "last_error_type")


def _dump(value):
    return json.dumps(value, ensure_ascii=False)


class Database:
    def __init__(self, path=None):
        self.path = path or os.path.join(APP_DIR, DB_NAME)
        self.warning = ""
        try:
            self.conn = self._open(self.path)
        except (sqlite3.Error, OSError):
            self.conn = self._recover()

    @staticmethod
    def _open(path):
        conn = sqlite3.connect(path)
        try:
            conn.row_factory = sqlite3.Row
            conn.executescript(SCHEMA)
            Database._seed(conn)
        except Exception:
            conn.close()
            raise
        return conn

    def _recover(self):
        """ملف تالف: نحتفظ بنسخة منه وننشئ غيره. تعذّرت الكتابة: ذاكرة مؤقتة."""
        try:
            if os.path.isfile(self.path):
                os.replace(self.path, self.path + ".damaged")
            conn = self._open(self.path)
            self.warning = "تعذّرت قراءة قاعدة البيانات القديمة، فتم إنشاء قاعدة جديدة."
        except (sqlite3.Error, OSError):
            conn = self._open(":memory:")
            self.warning = "تعذّرت الكتابة في مجلد التطبيق. يعمل التطبيق الآن بذاكرة مؤقتة."
        return conn

    @staticmethod
    def _seed(conn):
        """تحديث المحتوى عند كل تشغيل ضمن معاملة واحدة، دون لمس جدول progress."""
        wanted = {(ch["id"], n) for ch in CHAPTERS
                  for n in range(1, len(ch["exercises"]) + 1)}
        with conn:
            for cid, number in conn.execute(
                    "SELECT chapter_id, number FROM exercises").fetchall():
                if (cid, number) not in wanted:
                    conn.execute("DELETE FROM exercises WHERE chapter_id = ? "
                                 "AND number = ?", (cid, number))
            for (cid,) in conn.execute("SELECT id FROM chapters").fetchall():
                if cid not in {ch["id"] for ch in CHAPTERS}:
                    conn.execute("DELETE FROM chapters WHERE id = ?", (cid,))
            for ch in CHAPTERS:
                conn.execute(
                    "INSERT OR REPLACE INTO chapters VALUES (?, ?, ?, ?, ?)",
                    (ch["id"], ch["title"], _dump(ch["definition"]),
                     ch["youtube_url"], ch["video_file"]),
                )
                for number, ex in enumerate(ch["exercises"], start=1):
                    conn.execute(
                        "INSERT OR REPLACE INTO exercises VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (ch["id"], number, _dump(ex["question"]), ex["type"],
                         ex["answer"], _dump(ex["mistakes"]),
                         _dump(ex["hints"]), _dump(ex["correction"])),
                    )

    def chapters(self):
        rows = self.conn.execute("SELECT * FROM chapters ORDER BY id").fetchall()
        return [self._chapter(row) for row in rows]

    def chapter(self, chapter_id):
        row = self.conn.execute(
            "SELECT * FROM chapters WHERE id = ?", (chapter_id,)).fetchone()
        if row is None:
            raise LookupError("chapter %r not found" % chapter_id)
        return self._chapter(row)

    def exercise(self, chapter_id, number):
        row = self.conn.execute(
            "SELECT * FROM exercises WHERE chapter_id = ? AND number = ?",
            (chapter_id, number)).fetchone()
        if row is None:
            raise LookupError("exercise %r/%r not found" % (chapter_id, number))
        data = dict(row)
        for key in ("question", "mistakes", "hints", "correction"):
            data[key] = json.loads(data[key])
        return data

    @staticmethod
    def _chapter(row):
        data = dict(row)
        data["definition"] = json.loads(data["definition"])
        return data

    # ------------------------------------------------------ التقدّم (مجهول الهوية)
    @staticmethod
    def blank_progress(chapter_id, number):
        return {"chapter_id": chapter_id, "exercise_num": number, "attempts": 0,
                "solved": 0, "hints_used": 0, "transfer_solved": 0,
                "last_error_type": "", "updated_at": ""}

    def get_progress(self, chapter_id, number):
        row = self.conn.execute(
            "SELECT * FROM progress WHERE chapter_id = ? AND exercise_num = ?",
            (chapter_id, number)).fetchone()
        return dict(row) if row else self.blank_progress(chapter_id, number)

    def save_progress(self, chapter_id, number, **changes):
        """يدمج التغييرات في سطر التمرين (يُنشأ عند أول حفظ) ويعيد السطر."""
        unknown = set(changes) - set(PROGRESS_FIELDS)
        if unknown:
            raise ValueError("unknown progress fields: %s" % sorted(unknown))
        data = self.get_progress(chapter_id, number)
        data.update(changes)
        data["updated_at"] = datetime.now().isoformat(timespec="seconds")
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO progress (chapter_id, exercise_num, "
                "attempts, solved, hints_used, transfer_solved, last_error_type, "
                "updated_at) VALUES (:chapter_id, :exercise_num, :attempts, :solved, "
                ":hints_used, :transfer_solved, :last_error_type, :updated_at)", data)
        return data

    def chapter_stats(self, chapter_id):
        """إحصاءات المحور: عدد الحلول والمحاولات والتلميحات وتمارين التحقق."""
        total = self.conn.execute(
            "SELECT COUNT(*) FROM exercises WHERE chapter_id = ?",
            (chapter_id,)).fetchone()[0]
        rows = [self.get_progress(chapter_id, n) for n in range(1, total + 1)]
        return {
            "chapter_id": chapter_id, "total": total, "rows": rows,
            "solved": sum(1 for r in rows if r["solved"]),
            "attempts": sum(r["attempts"] for r in rows),
            "hints": sum(r["hints_used"] for r in rows),
            "transfer": sum(1 for r in rows if r["transfer_solved"] > 0),
        }

    def all_stats(self):
        ids = [row[0] for row in self.conn.execute("SELECT id FROM chapters ORDER BY id")]
        return [self.chapter_stats(cid) for cid in ids]

    def close(self):
        self.conn.close()
