"""
BiRefNet Pro Remover — High-Fidelity AI Background Remover
==========================================================
Desktop application powered by BiRefNet ONNX and DirectML acceleration.
Supports batch background removal with crash recovery, sub-pixel edge preservation,
multi-threaded CPU/GPU execution, and offline local model loading.
"""

import concurrent.futures
import json
import os
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

try:
    from rembg import new_session, remove
except ImportError:
    remove = None
    new_session = None

LOG_FILENAME = "birefnet_processing_log.json"
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def resolve_models_directory() -> Path:
    """
    Discovers the local models directory and sets U2NET_HOME to allow offline ONNX loading.
    """
    candidates = []
    if getattr(sys, "frozen", False):
        if hasattr(sys, "_MEIPASS"):
            candidates.append(Path(sys._MEIPASS) / "models")
        candidates.append(Path(sys.executable).resolve().parent / "models")
    candidates.append(Path(__file__).resolve().parent.parent / "models")
    candidates.append(Path.cwd() / "models")
    candidates.append(Path.home() / ".u2net")

    for candidate in candidates:
        if candidate.exists() and (candidate / "birefnet-general.onnx").exists():
            os.environ["U2NET_HOME"] = str(candidate)
            return candidate

    default_models = candidates[0] if getattr(sys, "frozen", False) else candidates[1]
    default_models.mkdir(parents=True, exist_ok=True)
    os.environ["U2NET_HOME"] = str(default_models)
    return default_models


MODELS_DIR = resolve_models_directory()


class RedirectText:
    def __init__(self, text_ctrl: ScrolledText):
        self.output = text_ctrl

    def write(self, string: str):
        try:
            self.output.insert(tk.END, string)
            self.output.see(tk.END)
        except Exception:
            pass

    def flush(self):
        pass


class BiRefNetProRemover(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BiRefNet Pro AI — Background Remover")
        self.geometry("740x800")
        self.minsize(680, 650)
        self.configure(padx=16, pady=14)

        self.selected_paths: List[str] = []
        self.input_mode = ""
        self.hardware_var = tk.StringVar(value="gpu")
        self.workers_var = tk.IntVar(value=1)
        self.resume_var = tk.BooleanVar(value=True)

        self.log_lock = threading.Lock()
        self.log_data: Dict[str, dict] = {}
        self.log_path: Optional[Path] = None

        self._build_ui()
        sys.stdout = RedirectText(self.log_box)
        sys.stderr = RedirectText(self.log_box)

    def _build_ui(self):
        style = ttk.Style()
        style.configure("TButton", padding=5, font=("Segoe UI", 9))
        style.configure("TLabelframe", padding=10)
        style.configure("Header.TLabel", font=("Segoe UI", 15, "bold"))

        # Header Title
        ttk.Label(self, text="🔮 BiRefNet Pro AI Background Remover", style="Header.TLabel").pack(anchor="w", pady=(0, 10))

        # 1. Input Section
        input_frame = ttk.LabelFrame(self, text=" 1. Input Image Selection ")
        input_frame.pack(fill="x", pady=5)

        btn_frame = ttk.Frame(input_frame)
        btn_frame.pack(fill="x", pady=4)

        ttk.Button(btn_frame, text="📁 Select Folder", command=self.select_folder, width=18).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="🖼️ Select Files", command=self.select_files, width=18).pack(side="left", padx=5)

        self.lbl_selected = ttk.Label(input_frame, text="Selected: None", foreground="#1a73e8")
        self.lbl_selected.pack(anchor="w", padx=5, pady=4)

        # 2. Hardware Acceleration
        hw_frame = ttk.LabelFrame(self, text=" 2. Hardware Acceleration ")
        hw_frame.pack(fill="x", pady=5)

        r_hw = ttk.Frame(hw_frame)
        r_hw.pack(fill="x", pady=3)
        ttk.Radiobutton(r_hw, text="🎮 DirectML GPU Acceleration (Fast)", variable=self.hardware_var, value="gpu").pack(side="left", padx=5)
        ttk.Radiobutton(r_hw, text="🧠 CPU Mode (Safe & Stable)", variable=self.hardware_var, value="cpu").pack(side="left", padx=20)

        # 3. Parallel Processing & Concurrency
        parallel_frame = ttk.LabelFrame(self, text=" 3. Concurrency & Performance ")
        parallel_frame.pack(fill="x", pady=5)

        r_workers = ttk.Frame(parallel_frame)
        r_workers.pack(fill="x", pady=3)
        ttk.Label(r_workers, text="Concurrent Workers:").pack(side="left", padx=5)
        ttk.Spinbox(r_workers, from_=1, to=8, textvariable=self.workers_var, width=5).pack(side="left", padx=5)
        ttk.Label(r_workers, text="(Use 1 for GPU; 2-4 for multi-core CPUs)", foreground="gray").pack(side="left", padx=10)

        # 4. Crash Recovery & Resume
        resume_frame = ttk.LabelFrame(self, text=" 4. Crash Recovery & Cache ")
        resume_frame.pack(fill="x", pady=5)

        r_res = ttk.Frame(resume_frame)
        r_res.pack(fill="x", pady=3)
        ttk.Checkbutton(
            r_res,
            text="♻️ Resume Mode — Skip already processed images",
            variable=self.resume_var,
        ).pack(side="left", padx=5)

        ttk.Button(r_res, text="🗑️ Clear Output Log", command=self.clear_log, width=18).pack(side="right", padx=5)

        # 5. Action Button
        self.start_btn = tk.Button(
            self,
            text="✨ START BIREFNET BACKGROUND REMOVAL ✨",
            font=("Segoe UI", 11, "bold"),
            bg="#2e7d32",
            fg="white",
            activebackground="#1b5e20",
            activeforeground="white",
            pady=6,
            command=self.start_processing,
        )
        self.start_btn.pack(fill="x", pady=10)

        # 6. Progress & Terminal Output
        self.progress_bar = ttk.Progressbar(self, orient="horizontal", mode="determinate")
        self.progress_bar.pack(fill="x", pady=(0, 8))

        log_frame = ttk.LabelFrame(self, text=" Processing Console ")
        log_frame.pack(fill="both", expand=True)

        self.log_box = ScrolledText(log_frame, height=10, bg="#121212", fg="#00ffcc", font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)

    def select_folder(self):
        folder = filedialog.askdirectory(title="Select Folder with Images")
        if folder:
            self.selected_paths = [folder]
            self.input_mode = "folder"
            self.lbl_selected.config(text=f"Selected Folder: {folder}")

    def select_files(self):
        files = filedialog.askopenfilenames(
            title="Select Images",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.webp *.bmp *.tiff"), ("All Files", "*.*")],
        )
        if files:
            self.selected_paths = list(files)
            self.input_mode = "files"
            self.lbl_selected.config(text=f"Selected: {len(files)} image file(s)")

    def _resolve_out_dir(self) -> Optional[Path]:
        if self.input_mode == "folder" and self.selected_paths:
            return Path(self.selected_paths[0]) / "Output_BiRefNet_HQ"
        elif self.input_mode == "files" and self.selected_paths:
            return Path(self.selected_paths[0]).parent / "Output_BiRefNet_HQ"
        return None

    def clear_log(self):
        out_dir = self._resolve_out_dir()
        if not out_dir:
            messagebox.showwarning("Warning", "Please select input images or folder first.")
            return
        log_path = out_dir / LOG_FILENAME
        if log_path.exists():
            confirm = messagebox.askyesno("Confirm Clear", f"Delete log cache?\n{log_path}")
            if confirm:
                log_path.unlink()
                messagebox.showinfo("Done", "Processing log cleared.")
        else:
            messagebox.showinfo("Info", "No log cache found in target destination.")

    def start_processing(self):
        if not self.selected_paths:
            messagebox.showwarning("Missing Input", "Please select images or a folder first.")
            return

        if remove is None or new_session is None:
            messagebox.showerror("Missing Dependency", "Required library 'rembg' is not installed or available.")
            return

        self.start_btn.config(state="disabled", text="⚡ Processing AI Masking...", bg="#555")
        self.progress_bar["value"] = 0
        self.log_box.delete("1.0", tk.END)

        threading.Thread(target=self._process_core, daemon=True).start()

    @staticmethod
    def format_time(seconds: float) -> str:
        mins, secs = divmod(int(seconds), 60)
        hours, mins = divmod(mins, 60)
        if hours > 0:
            return f"{hours}h {mins}m {secs}s"
        elif mins > 0:
            return f"{mins}m {secs}s"
        return f"{secs}s"

    def _load_log(self, out_dir: Path) -> Dict[str, dict]:
        log_path = out_dir / LOG_FILENAME
        self.log_path = log_path
        if log_path.exists():
            try:
                with open(log_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"[!] Warning: Log corruption detected, resetting: {e}")
                return {}
        return {}

    def _save_log_entry(self, key: str, entry: dict):
        if not self.log_path:
            return
        with self.log_lock:
            self.log_data[key] = entry
            tmp_path = self.log_path.with_suffix(".tmp")
            try:
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(self.log_data, f, indent=2)
                os.replace(tmp_path, self.log_path)
            except OSError as e:
                print(f"[!] Log save error: {e}")

    @staticmethod
    def _file_fingerprint(file_path: Path) -> dict:
        stat = file_path.stat()
        return {"size": stat.st_size, "mtime": stat.st_mtime}

    def _is_already_done(self, file_path: Path, out_dir: Path) -> bool:
        key = file_path.name
        entry = self.log_data.get(key)
        if not entry or entry.get("status") != "done":
            return False

        fp = self._file_fingerprint(file_path)
        if entry.get("size") != fp["size"] or entry.get("mtime") != fp["mtime"]:
            return False

        out_file = out_dir / entry.get("output", f"{file_path.stem}.png")
        return out_file.exists()

    def _process_core(self):
        try:
            if self.input_mode == "folder":
                src_path = Path(self.selected_paths[0])
                out_dir = src_path / "Output_BiRefNet_HQ"
                all_files = [p for p in src_path.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS]
            else:
                all_files = [Path(p) for p in self.selected_paths]
                out_dir = all_files[0].parent / "Output_BiRefNet_HQ"

            out_dir.mkdir(parents=True, exist_ok=True)

            if not all_files:
                print("❌ Error: No supported images found in selection.")
                self._finish()
                return

            self.log_data = self._load_log(out_dir)

            resume_enabled = self.resume_var.get()
            if resume_enabled and self.log_data:
                files_to_process = [f for f in all_files if not self._is_already_done(f, out_dir)]
                skipped = len(all_files) - len(files_to_process)
                if skipped > 0:
                    print(f"[♻️] Resume Mode: {skipped} file(s) already processed and verified.")
            else:
                files_to_process = all_files

            total_all = len(all_files)
            total = len(files_to_process)

            if total == 0:
                print(f"\n✅ All {total_all} images are already processed!")
                self.progress_bar["maximum"] = total_all
                self.progress_bar["value"] = total_all
                self._finish()
                return

            self.progress_bar["maximum"] = total
            hardware = self.hardware_var.get()
            workers = max(1, self.workers_var.get())

            providers = ["DmlExecutionProvider", "CPUExecutionProvider"] if hardware == "gpu" else ["CPUExecutionProvider"]

            print("=" * 60)
            print("[*] Model: BiRefNet-General (High-Fidelity Edge Segmentation)")
            print(f"[*] Hardware: {hardware.upper()} ({providers[0]}) | Workers: {workers}")
            print(f"[*] Models Directory: {os.environ.get('U2NET_HOME', MODELS_DIR)}")
            print(f"[*] Batch Queue: {total} to process ({total_all} total)")
            print("=" * 60 + "\n")

            try:
                ai_session = new_session("birefnet-general", providers=providers)
                print("[+] BiRefNet ONNX engine initialized successfully!\n")
            except Exception as e:
                print(f"[!] DirectML initialization failed: {e}")
                print("[*] Falling back to CPUExecutionProvider...")
                try:
                    ai_session = new_session("birefnet-general", providers=["CPUExecutionProvider"])
                    print("[+] BiRefNet CPU fallback initialized successfully!\n")
                except Exception as e_cpu:
                    print(f"\n❌ Fatal Model Loading Error: {e_cpu}")
                    self._finish()
                    return

            def process_image(file_path: Path) -> Tuple[bool, str, str]:
                out_file = out_dir / f"{file_path.stem}.png"
                fp = self._file_fingerprint(file_path)
                try:
                    with Image.open(file_path) as img:
                        result_img = remove(img, session=ai_session)
                        result_img.save(out_file, "PNG")

                    self._save_log_entry(file_path.name, {
                        "status": "done",
                        "output": out_file.name,
                        "size": fp["size"],
                        "mtime": fp["mtime"],
                        "timestamp": time.time(),
                    })
                    return True, file_path.name, ""
                except Exception as ex:
                    self._save_log_entry(file_path.name, {
                        "status": "failed",
                        "size": fp["size"],
                        "mtime": fp["mtime"],
                        "error": str(ex),
                        "timestamp": time.time(),
                    })
                    return False, file_path.name, str(ex)

            start_time = time.time()
            completed = 0

            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {executor.submit(process_image, fp): fp for fp in files_to_process}

                for future in concurrent.futures.as_completed(futures):
                    success, fname, err = future.result()
                    completed += 1

                    elapsed_time = time.time() - start_time
                    avg_time = elapsed_time / completed
                    remaining = total - completed
                    eta = avg_time * remaining

                    status = "✅" if success else "❌"
                    print(f"[{completed}/{total}] {status} {fname} | Elapsed: {self.format_time(elapsed_time)} | ETA: {self.format_time(eta)}")
                    if not success:
                        print(f"   ↳ Error: {err}")

                    self.after(0, lambda v=completed: self.progress_bar.configure(value=v))

            total_time = time.time() - start_time
            print("\n" + "=" * 60)
            print(f"🎉 Completed {completed} image(s) in {self.format_time(total_time)}!")
            print(f"📁 Destination Folder: {out_dir}")
            print("=" * 60 + "\n")
        finally:
            self._finish()

    def _finish(self):
        self.start_btn.config(state="normal", text="✨ START BIREFNET BACKGROUND REMOVAL ✨", bg="#2e7d32")


if __name__ == "__main__":
    app = BiRefNetProRemover()
    app.mainloop()
