"""
Vocal Remover GUI
Calls worker.py as a subprocess so heavy ML imports never touch the GUI process.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess, sys, os, threading
from pathlib import Path

BG      = "#0d0d0d"
PANEL   = "#141414"
CARD    = "#1c1c1c"
ACCENT  = "#c8ff00"
RED     = "#ff3e6c"
DIM     = "#3a3a3a"
TEXT    = "#f0f0f0"
SUB     = "#888888"
GREEN   = "#00e5a0"
MONO    = ("Consolas", 9)
UI      = ("Segoe UI", 10)
HEAD    = ("Segoe UI", 20, "bold")
SMALL   = ("Segoe UI", 9)

WORKER  = str(Path(__file__).parent / "worker.py")


class App:
    def __init__(self, root):
        self.root       = root
        self.input_file = None
        self.output_dir = None
        self.out_stem   = None
        self.processing = False
        root.title("Vocal Remover")
        root.geometry("700x560")
        root.resizable(False, False)
        root.configure(bg=BG)
        self._ui()

    # ── build UI ─────────────────────────────────────────────
    def _ui(self):
        hdr = tk.Frame(self.root, bg=PANEL, height=70)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        tk.Label(hdr, text="VOCAL REMOVER", font=HEAD,
                 fg=ACCENT, bg=PANEL).pack(side="left", padx=25, pady=14)
        tk.Label(hdr, text=" Demucs AI ", font=("Segoe UI", 8, "bold"),
                 fg=BG, bg=ACCENT, padx=6, pady=2).pack(side="left", pady=22)
        tk.Label(hdr, text="Strip vocals  Keep instrumentals",
                 font=SMALL, fg=SUB, bg=PANEL).pack(side="right", padx=25)
        tk.Frame(self.root, bg=DIM, height=1).pack(fill="x")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=30, pady=20)

        self._sec(body, "INPUT FILE")
        ic = tk.Frame(body, bg=CARD, padx=12, pady=10)
        ic.pack(fill="x", pady=(4, 14))
        self.file_lbl = tk.Label(ic, text="No file selected - click Browse",
                                 font=UI, fg=SUB, bg=CARD, anchor="w")
        self.file_lbl.pack(side="left", fill="x", expand=True)
        self._btn(ic, "Browse", self.pick_file, ACCENT, BG).pack(side="right")

        self._sec(body, "OUTPUT FOLDER")
        oc = tk.Frame(body, bg=CARD, padx=12, pady=10)
        oc.pack(fill="x", pady=(4, 20))
        self.out_lbl = tk.Label(oc, text="Same folder as input file (default)",
                                font=UI, fg=SUB, bg=CARD, anchor="w")
        self.out_lbl.pack(side="left", fill="x", expand=True)
        self._btn(oc, "Choose", self.pick_out, DIM, TEXT).pack(side="right")

        self.run_btn = self._btn(body, "  REMOVE VOCALS", self.start,
                                 RED, TEXT, font=("Segoe UI", 12, "bold"),
                                 padx=30, pady=12)
        self.run_btn.pack(pady=(0, 16))
        self.run_btn.configure(state="disabled")

        sty = ttk.Style()
        sty.theme_use("clam")
        sty.configure("V.Horizontal.TProgressbar",
                      troughcolor=CARD, background=ACCENT,
                      lightcolor=ACCENT, darkcolor=ACCENT, thickness=4)
        self.bar = ttk.Progressbar(body, style="V.Horizontal.TProgressbar",
                                   mode="indeterminate", length=640)
        self.bar.pack(fill="x", pady=(0, 12))

        self._sec(body, "STATUS LOG")
        lf = tk.Frame(body, bg=CARD)
        lf.pack(fill="both", expand=True, pady=(4, 10))
        self.log = tk.Text(lf, bg=CARD, fg=GREEN, font=MONO,
                           relief="flat", state="disabled", wrap="word",
                           height=7, padx=10, pady=8,
                           insertbackground=ACCENT, selectbackground=DIM)
        sb = ttk.Scrollbar(lf, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        self.log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.open_btn = self._btn(body, "  Open Output Folder",
                                  self.open_folder, GREEN, BG,
                                  font=("Segoe UI", 10, "bold"),
                                  padx=20, pady=8)
        self._write("Ready.  Select an MP3 / WAV / FLAC / M4A file to begin.")

    @staticmethod
    def _sec(p, t):
        tk.Label(p, text=t, font=("Segoe UI", 8, "bold"),
                 fg=SUB, bg=BG, anchor="w").pack(fill="x")

    @staticmethod
    def _btn(p, t, cmd, bg, fg, font=UI, padx=12, pady=6, **kw):
        return tk.Button(p, text=t, command=cmd, bg=bg, fg=fg,
                         font=font, relief="flat", cursor="hand2",
                         activebackground=bg, activeforeground=fg,
                         padx=padx, pady=pady, **kw)

    # ── actions ──────────────────────────────────────────────
    def pick_file(self):
        p = filedialog.askopenfilename(
            title="Select Audio File",
            filetypes=[("Audio", "*.mp3 *.wav *.flac *.ogg *.m4a *.aac"),
                       ("All", "*.*")])
        if not p:
            return
        self.input_file = p
        name = Path(p).name
        self.file_lbl.configure(
            text=(name if len(name) < 62 else "..." + name[-59:]), fg=TEXT)
        self.run_btn.configure(state="normal")
        self._write("Selected: " + name)
        if not self.output_dir:
            self.out_lbl.configure(text=str(Path(p).parent), fg=SUB)

    def pick_out(self):
        p = filedialog.askdirectory(title="Select Output Folder")
        if p:
            self.output_dir = p
            self.out_lbl.configure(text=p, fg=TEXT)

    def start(self):
        if not self.input_file or self.processing:
            return
        self.processing = True
        self.run_btn.configure(state="disabled", text="Processing...")
        self.open_btn.pack_forget()
        self.bar.start(12)
        self._write("\n--- Starting vocal removal ---")
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        out = (Path(self.output_dir) if self.output_dir
               else Path(self.input_file).parent)
        cmd = [sys.executable, WORKER,
               "--input",  self.input_file,
               "--output", str(out)]
        try:
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1, encoding="utf-8", errors="replace")
            out_stem = None
            for line in proc.stdout:
                line = line.rstrip()
                if line.startswith("DONE:"):
                    parts = line[5:].split("|")
                    nv, v = parts[0].strip(), parts[1].strip()
                    out_stem = str(Path(nv).parent)
                    self.out_stem = out_stem
                    self.root.after(0, self._success, nv, v)
                    return
                if line:
                    self.root.after(0, self._write, line)
            proc.wait()
            if proc.returncode != 0:
                self.root.after(0, self._error,
                                "Worker exited with error - see log above.")
        except Exception as e:
            self.root.after(0, self._error, str(e))

    def _success(self, nv, v):
        self.bar.stop()
        self.processing = False
        self.run_btn.configure(state="normal", text="  REMOVE VOCALS")
        self._write("\nDone!")
        self._write("Instrumentals: " + nv)
        self._write("Vocals only:   " + v)
        self.open_btn.pack(pady=(6, 0))

    def _error(self, msg):
        self.bar.stop()
        self.processing = False
        self.run_btn.configure(state="normal", text="  REMOVE VOCALS")
        self._write("\nError: " + msg)
        messagebox.showerror("Error", msg)

    def open_folder(self):
        if self.out_stem and os.path.isdir(self.out_stem):
            os.startfile(self.out_stem)

    def _write(self, msg):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
