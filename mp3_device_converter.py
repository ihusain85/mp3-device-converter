"""
MP3 Device Converter - Windows app
Converts audio files (and web audio links you have the right to download)
into MP3 files that play on old button phones (Symphony, GDL, Nokia, etc.),
basic MP3 players and Bluetooth MP3 players.

Needs ffmpeg.exe (required) and yt-dlp.exe (only for links) either on PATH
or in the same folder as this app.
"""
import os
import re
import sys
import shutil
import queue
import tempfile
import threading
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# name: (bitrate, sample rate, channels, note)
PROFILES = {
    "Button phone - safest (Symphony / Nokia / GDL)": ("128k", "44100", "2", "128 kbps stereo, plays on almost every phone"),
    "Button phone - small file (saves memory card)": ("64k", "44100", "1", "64 kbps mono, tiny files, fine for speaker"),
    "MP3 player / Bluetooth MP3 player": ("192k", "44100", "2", "192 kbps stereo, good all-round quality"),
    "High quality (modern players)": ("320k", "44100", "2", "320 kbps stereo, biggest files"),
}


def find_tool(name):
    local = os.path.join(APP_DIR, name + ".exe")
    if os.path.isfile(local):
        return local
    return shutil.which(name)


def simple_name(title, index):
    """ASCII-only, short filename: old phones often fail on long or unicode names."""
    s = re.sub(r"[^A-Za-z0-9 _-]+", "", title).strip()
    s = re.sub(r"\s+", "_", s)[:40].strip("_")
    return s or "track_%02d" % index


def clean_name(title):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "", title).strip()
    return s[:100] or "track"


class App:
    def __init__(self, root):
        self.root = root
        root.title("MP3 Device Converter")
        root.geometry("720x560")
        self.q = queue.Queue()
        self.items = []  # file paths or URLs
        self.out_dir = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Music", "Converted"))
        self.profile = tk.StringVar(value=list(PROFILES)[0])
        self.simple = tk.BooleanVar(value=True)
        self.strip_art = tk.BooleanVar(value=True)
        self.running = False
        self.build_ui()
        self.root.after(100, self.poll)
        self.log("Ready. Add files or links, pick your device, press Convert.")
        if not find_tool("ffmpeg"):
            self.log("WARNING: ffmpeg.exe not found. Put it next to this app.")

    def build_ui(self):
        p = {"padx": 10, "pady": 4}
        f = ttk.Frame(self.root)
        f.pack(fill="both", expand=True, padx=8, pady=8)

        ttk.Label(f, text="1. Add audio/video files or a link").pack(anchor="w", **p)
        row = ttk.Frame(f); row.pack(fill="x", **p)
        self.url = ttk.Entry(row)
        self.url.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Add link", command=self.add_url).pack(side="left", padx=4)
        ttk.Button(row, text="Add files...", command=self.add_files).pack(side="left")

        lrow = ttk.Frame(f); lrow.pack(fill="both", expand=True, **p)
        self.lb = tk.Listbox(lrow, height=6, selectmode="extended")
        self.lb.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(lrow, command=self.lb.yview); sb.pack(side="left", fill="y")
        self.lb.config(yscrollcommand=sb.set)
        ttk.Button(lrow, text="Remove", command=self.remove).pack(side="left", padx=4, anchor="n")

        ttk.Label(f, text="2. Choose your device").pack(anchor="w", **p)
        cb = ttk.Combobox(f, textvariable=self.profile, values=list(PROFILES), state="readonly")
        cb.pack(fill="x", **p)
        cb.bind("<<ComboboxSelected>>", lambda e: self.show_note())
        self.note = ttk.Label(f, foreground="#555"); self.note.pack(anchor="w", padx=10)
        self.show_note()
        ttk.Checkbutton(f, text="Simple file names (recommended for button phones)", variable=self.simple).pack(anchor="w", **p)
        ttk.Checkbutton(f, text="Remove cover art (some old players cannot read it)", variable=self.strip_art).pack(anchor="w", padx=10)

        ttk.Label(f, text="3. Save to").pack(anchor="w", **p)
        row = ttk.Frame(f); row.pack(fill="x", **p)
        ttk.Entry(row, textvariable=self.out_dir).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Browse...", command=self.browse).pack(side="left", padx=4)

        self.btn = ttk.Button(f, text="Convert to MP3", command=self.start)
        self.btn.pack(fill="x", **p)
        self.bar = ttk.Progressbar(f, maximum=100); self.bar.pack(fill="x", **p)
        self.logbox = tk.Text(f, height=8, state="disabled", wrap="word")
        self.logbox.pack(fill="both", expand=True, **p)

    def show_note(self):
        self.note.config(text=PROFILES[self.profile.get()][3])

    def log(self, msg):
        self.logbox.config(state="normal")
        self.logbox.insert("end", msg + "\n")
        self.logbox.see("end")
        self.logbox.config(state="disabled")

    def add_url(self):
        u = self.url.get().strip()
        if u.startswith("http"):
            self.items.append(u); self.lb.insert("end", u); self.url.delete(0, "end")

    def add_files(self):
        for fp in filedialog.askopenfilenames(title="Choose files"):
            self.items.append(fp); self.lb.insert("end", fp)

    def remove(self):
        for i in reversed(self.lb.curselection()):
            self.lb.delete(i); del self.items[i]

    def browse(self):
        d = filedialog.askdirectory()
        if d:
            self.out_dir.set(d)

    def start(self):
        if self.running or not self.items:
            return
        if not find_tool("ffmpeg"):
            messagebox.showerror("ffmpeg missing", "Put ffmpeg.exe in the same folder as this app.")
            return
        self.running = True
        self.btn.config(state="disabled")
        self.bar["value"] = 0
        args = (list(self.items), self.out_dir.get(), PROFILES[self.profile.get()], self.simple.get(), self.strip_art.get())
        threading.Thread(target=self.work, args=args, daemon=True).start()

    def run(self, cmd):
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)

    def work(self, items, out_dir, prof, simple, strip_art):
        br, sr, ch, _ = prof
        ffmpeg = find_tool("ffmpeg")
        os.makedirs(out_dir, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix="mp3conv_")
        ok = 0
        try:
            for n, src in enumerate(items, 1):
                self.q.put(("log", "[%d/%d] %s" % (n, len(items), src)))
                try:
                    if src.startswith("http"):
                        ytdlp = find_tool("yt-dlp")
                        if not ytdlp:
                            self.q.put(("log", "  yt-dlp.exe not found - put it next to this app."))
                            continue
                        self.q.put(("log", "  Downloading audio..."))
                        r = self.run([ytdlp, "--no-playlist", "-f", "bestaudio/best", "-o",
                                      os.path.join(tmp, "%(title)s.%(ext)s"), src])
                        files = [os.path.join(tmp, x) for x in os.listdir(tmp)]
                        if r.returncode != 0 or not files:
                            self.q.put(("log", "  Download failed: " + (r.stderr.strip().splitlines() or ["unknown error"])[-1]))
                            continue
                        path = max(files, key=os.path.getmtime)
                    else:
                        path = src
                    title = os.path.splitext(os.path.basename(path))[0]
                    base = simple_name(title, n) if simple else clean_name(title)
                    out = os.path.join(out_dir, base + ".mp3")
                    k = 1
                    while os.path.exists(out):
                        k += 1; out = os.path.join(out_dir, "%s_%d.mp3" % (base, k))
                    cmd = [ffmpeg, "-y", "-i", path, "-map", "0:a:0", "-vn" if strip_art else "-vn",
                           "-map_metadata", "0", "-c:a", "libmp3lame", "-b:a", br, "-ar", sr, "-ac", ch,
                           "-id3v2_version", "3", "-write_id3v1", "1", "-write_xing", "0", out]
                    r = self.run(cmd)
                    if r.returncode == 0:
                        ok += 1
                        self.q.put(("log", "  Done: " + out))
                    else:
                        self.q.put(("log", "  Convert failed: " + (r.stderr.strip().splitlines() or ["unknown error"])[-1]))
                finally:
                    for x in os.listdir(tmp):
                        try: os.remove(os.path.join(tmp, x))
                        except OSError: pass
                    self.q.put(("progress", n * 100 / len(items)))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            self.q.put(("done", "Finished: %d of %d converted. Copy the MP3 files to your device." % (ok, len(items))))

    def poll(self):
        try:
            while True:
                kind, val = self.q.get_nowait()
                if kind == "log": self.log(val)
                elif kind == "progress": self.bar["value"] = val
                elif kind == "done":
                    self.log(val); self.running = False; self.btn.config(state="normal")
        except queue.Empty:
            pass
        self.root.after(100, self.poll)


if __name__ == "__main__":
    r = tk.Tk()
    App(r)
    r.mainloop()
