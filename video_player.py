# -*- coding: utf-8 -*-
"""مشغل فيديو بالصوت داخل نافذة Tkinter (يعتمد على الحزمة ffpyplayer).

اضغط على الصورة للإيقاف المؤقت أو المتابعة.
"""

import time
import tkinter as tk

try:
    from ffpyplayer.player import MediaPlayer
except Exception:  # الحزمة غير مثبتة أو تعذّر تحميل مكتباتها
    MediaPlayer = None

MAX_WIDTH, MAX_HEIGHT = 640, 360
START_TIMEOUT = 10.0   # ثوان دون أي صورة = فشل


def available():
    return MediaPlayer is not None


def fit(width, height, max_width, max_height):
    scale = min(max_width / width, max_height / height)
    return max(2, int(width * scale) // 2 * 2), max(2, int(height * scale) // 2 * 2)


class VideoPlayer(tk.Frame):
    def __init__(self, parent, path, on_end, on_error, max_width=MAX_WIDTH):
        """يرمي استثناء إذا تعذّر إنشاء المشغل."""
        super().__init__(parent, bg="black")
        self.on_end, self.on_error = on_end, on_error
        self.max_width = max(160, min(max_width, MAX_WIDTH))
        self.job = self.photo = self.player = None
        self.frames = 0
        self.paused = False
        self.sized = False
        self.screen = tk.Label(self, bg="black", cursor="hand2", bd=0)
        self.screen.pack()
        self.screen.bind("<Button-1>", self.toggle_pause)
        self.player = MediaPlayer(path, ff_opts={"out_fmt": "rgb24"}, loglevel="error")
        self.started = time.monotonic()
        self._schedule(10)

    def _schedule(self, delay):
        self.job = self.after(delay, self._tick)

    def _tick(self):
        self.job = None
        if self.player is None:
            return
        try:
            self._step()
        except Exception as error:
            self.stop()
            self.on_error(error)

    def _step(self):
        if not self.sized:
            size = self.player.get_metadata().get("src_vid_size") or (0, 0)
            if size[0] > 0 and size[1] > 0:
                self.player.set_size(*fit(size[0], size[1], self.max_width, MAX_HEIGHT))
                self.sized = True
        frame, value = self.player.get_frame()
        if value == "eof":
            shown = self.frames
            self.stop()
            if shown:
                self.on_end()
            else:
                self.on_error(RuntimeError("no video frames"))
            return
        if frame is None:
            if not self.frames and time.monotonic() - self.started > START_TIMEOUT:
                raise RuntimeError("video did not start")
            self._schedule(15)
            return
        self._show(frame[0])
        delay = value if isinstance(value, float) else 0.03
        self._schedule(max(1, min(int(delay * 1000), 500)))

    def _show(self, image):
        width, height = image.get_size()
        data = bytes(image.to_bytearray()[0])
        stride = image.get_linesizes()[0]
        if stride != width * 3:      # إزالة الحشو في آخر كل سطر
            data = b"".join(data[row * stride:row * stride + width * 3]
                            for row in range(height))
        header = b"P6 %d %d 255\n" % (width, height)
        self.photo = tk.PhotoImage(master=self, data=header + data, format="PPM")
        self.screen.configure(image=self.photo)
        self.frames += 1

    def toggle_pause(self, _event=None):
        if self.player is not None:
            self.paused = not self.paused
            self.player.set_pause(self.paused)

    def stop(self):
        """يوقف الصورة والصوت. يمكن استدعاؤها أكثر من مرة."""
        if self.job is not None:
            self.after_cancel(self.job)
            self.job = None
        player, self.player = self.player, None
        if player is not None:
            player.close_player()

    def destroy(self):
        self.stop()
        super().destroy()
