import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
import sys
import json
import cv2
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.video_processor import VideoProcessor
from modules.damage_detector import DamageDetector
from modules.classifier import DamageClassifier
from modules.api_client import APIClient
from utils.visualizer import Visualizer
from utils.helpers import Timer, save_json_result, format_filesize, format_duration
from config import *


class RoadCrackDetectorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Road Crack Detection System")
        self.root.geometry("800x650")
        self.root.resizable(True, True)

        try:
            self.root.iconbitmap(default="")
        except:
            pass

        self.video_path = None
        self.output_dir = RESULTS_DIR
        self.is_processing = False

        self.setup_styles()
        self.build_ui()
        self.update_status("Siap. Pilih video untuk memulai analisis.")

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("vista")
        self.bg_color = "#f0f0f0"
        self.root.configure(bg=self.bg_color)

    def build_ui(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        header = ttk.Label(
            main_frame,
            text="SISTEM DETEKSI KERUSAKAN JALAN",
            font=("Arial", 16, "bold"),
        )
        header.pack(pady=(0, 10))

        subtitle = ttk.Label(
            main_frame,
            text="Berdasarkan Pengolahan Citra Digital",
            font=("Arial", 9),
        )
        subtitle.pack(pady=(0, 15))

        self.file_frame = ttk.LabelFrame(main_frame, text="Pilih Video", padding=10)
        self.file_frame.pack(fill=tk.X, pady=5)

        file_row = ttk.Frame(self.file_frame)
        file_row.pack(fill=tk.X)

        self.file_path_var = tk.StringVar()
        self.file_entry = ttk.Entry(
            file_row, textvariable=self.file_path_var, state="readonly"
        )
        self.file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        self.browse_btn = ttk.Button(
            file_row, text="Browse", command=self.browse_video, width=10
        )
        self.browse_btn.pack(side=tk.RIGHT)

        self.options_frame = ttk.LabelFrame(
            main_frame, text="Opsi Analisis", padding=10
        )
        self.options_frame.pack(fill=tk.X, pady=5)

        options_row = ttk.Frame(self.options_frame)
        options_row.pack(fill=tk.X)

        ttk.Label(options_row, text="Interval Frame:").pack(side=tk.LEFT, padx=(5, 5))
        self.interval_var = tk.IntVar(value=FRAME_INTERVAL)
        self.interval_spin = ttk.Spinbox(
            options_row, from_=1, to=100, textvariable=self.interval_var, width=5
        )
        self.interval_spin.pack(side=tk.LEFT)

        ttk.Label(options_row, text="API Upload:").pack(
            side=tk.LEFT, padx=(20, 5)
        )
        self.api_var = tk.BooleanVar(value=ENABLE_API_UPLOAD)
        ttk.Checkbutton(
            options_row, text="Aktif", variable=self.api_var
        ).pack(side=tk.LEFT)

        self.action_frame = ttk.Frame(main_frame)
        self.action_frame.pack(fill=tk.X, pady=10)

        self.process_btn = ttk.Button(
            self.action_frame,
            text="PROSES VIDEO",
            command=self.start_processing,
            width=20,
        )
        self.process_btn.pack(side=tk.LEFT, padx=5)

        self.open_output_btn = ttk.Button(
            self.action_frame,
            text="Buka Output",
            command=self.open_output_folder,
            width=15,
        )
        self.open_output_btn.pack(side=tk.LEFT, padx=5)

        self.progress = ttk.Progressbar(
            main_frame, mode="determinate", value=0
        )
        self.progress.pack(fill=tk.X, pady=5)

        self.log_frame = ttk.LabelFrame(main_frame, text="Log Proses", padding=5)
        self.log_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.log_text = scrolledtext.ScrolledText(
            self.log_frame,
            height=12,
            font=("Consolas", 9),
            bg="#1e1e1e",
            fg="#d4d4d4",
            state="disabled",
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        self.status_bar = ttk.Label(
            self.root, text="Siap", relief=tk.SUNKEN, anchor=tk.W
        )
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def browse_video(self):
        path = filedialog.askopenfilename(
            title="Pilih Video Jalan",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mov *.mkv *.wmv"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.video_path = path
            self.file_path_var.set(path)
            self.log(f"Video dipilih: {Path(path).name}")
            self.update_status(
                f"Video: {Path(path).name} ({format_filesize(Path(path).stat().st_size)})"
            )

    def log(self, message):
        self.log_text.configure(state="normal")
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state="disabled")
        self.root.update_idletasks()

    def update_status(self, text):
        self.status_bar.configure(text=text)
        self.root.update_idletasks()

    def update_progress(self, value, max_val=100):
        pct = int((value / max_val) * 100)
        self.progress["value"] = pct
        self.root.update_idletasks()

    def open_output_folder(self):
        path = str(self.output_dir)
        if Path(path).exists():
            os.startfile(path)
        else:
            messagebox.showinfo("Info", "Folder output belum tersedia.")

    def set_processing_state(self, processing):
        self.is_processing = processing
        state = "disabled" if processing else "normal"
        self.browse_btn.configure(state=state)
        self.process_btn.configure(state=state)

        if processing:
            self.process_btn.configure(text="MEMPROSES...")
        else:
            self.process_btn.configure(text="PROSES VIDEO")

        self.root.update_idletasks()

    def start_processing(self):
        if self.is_processing:
            return

        if not self.video_path or not Path(self.video_path).exists():
            messagebox.showerror("Error", "Pilih video terlebih dahulu!")
            return

        self.set_processing_state(True)
        self.progress["value"] = 0
        self.log_text.configure(state="normal")
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state="disabled")

        thread = threading.Thread(target=self.process_video, daemon=True)
        thread.start()

    def process_video(self):
        timer = Timer().start()
        try:
            self.log("=" * 50)
            self.log("MEMULAI ANALISIS VIDEO")
            self.log("=" * 50)
            self.update_status("Membuka video...")

            processor = VideoProcessor(
                self.video_path,
                FRAMES_DIR,
                frame_interval=self.interval_var.get(),
            )
            processor.open()
            info = processor.get_info()
            self.log(f"Video: {info['filename']}")
            self.log(f"Resolusi: {info['width']}x{info['height']}")
            self.log(f"FPS: {info['fps']:.2f}")
            self.log(f"Durasi: {format_duration(info['duration'])}")
            self.log(f"Total Frame: {info['total_frames']}")
            self.log(f"Interval Ekstraksi: {self.interval_var.get()} frame")
            self.log("-" * 50)

            self.update_status("Mengekstrak frame...")
            extracted_frames = processor.extract_frames()
            self.log(f"Frame terekstrak: {len(extracted_frames)} frame")
            processor.close()

            detector = DamageDetector(
                min_area=MIN_CONTOUR_AREA,
                max_area=MAX_CONTOUR_AREA,
            )
            classifier = DamageClassifier()
            visualizer = Visualizer()

            all_results = {
                "video_info": info,
                "frames": [],
                "summary": {
                    "retak": 0,
                    "lubang": 0,
                    "tidak_rata": 0,
                    "normal": 0,
                    "tidak_teridentifikasi": 0,
                },
                "total_damage": 0,
            }

            annotated_frames = []

            total = len(extracted_frames)
            for idx, frame_data in enumerate(extracted_frames):
                self.update_status(
                    f"Memproses frame {idx+1}/{total}..."
                )
                self.update_progress(idx + 1, total)

                image = frame_data["image"]
                frame_result = {
                    "frame_number": frame_data["frame_number"],
                    "timestamp": frame_data["timestamp"],
                    "detections": [],
                }

                damage_regions, edge_map = detector.detect_damage(image)

                classifications = []
                for region in damage_regions:
                    cls = classifier.classify(region, image)
                    classifications.append(cls)

                    dt = cls["damage_type"]
                    if dt in all_results["summary"]:
                        all_results["summary"][dt] += 1

                    frame_result["detections"].append({
                        "bbox": region["bbox"],
                        "area": region["area"],
                        "perimeter": region["perimeter"],
                        **cls,
                    })

                annotated = visualizer.draw_detections(
                    image, damage_regions, classifications
                )

                cv2.putText(
                    annotated,
                    f"Frame: {frame_data['frame_number']} | Deteksi: {len(damage_regions)}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2,
                )

                result_path = str(
                    RESULTS_DIR
                    / f"result_{frame_data['frame_number']:06d}.jpg"
                )
                cv2.imwrite(result_path, annotated)
                frame_result["result_path"] = result_path

                annotated_frames.append(annotated)
                all_results["frames"].append(frame_result)

                self.log(
                    f"Frame {frame_data['frame_number']}: "
                    f"{len(damage_regions)} kerusakan terdeteksi"
                )

            all_results["total_damage"] = sum(
                v for k, v in all_results["summary"].items()
                if k != "normal" and k != "tidak_teridentifikasi"
            )

            self.update_status("Membuat video output...")
            output_video_path = str(
                RESULTS_DIR / f"{Path(self.video_path).stem}_annotated.mp4"
            )
            processor.create_output_video(annotated_frames, output_video_path)
            self.log(f"Video output: {output_video_path}")

            json_path = str(
                RESULTS_DIR / f"{Path(self.video_path).stem}_results.json"
            )
            save_json_result(all_results, json_path)
            self.log(f"Hasil JSON: {json_path}")

            elapsed = timer.stop()
            self.log("=" * 50)
            self.log(f"ANALISIS SELESAI dalam {elapsed:.2f} detik")
            self.log(f"Total kerusakan: {all_results['total_damage']}")
            self.log(f"  - Retak: {all_results['summary']['retak']}")
            self.log(f"  - Lubang: {all_results['summary']['lubang']}")
            self.log(f"  - Tidak Rata: {all_results['summary']['tidak_rata']}")
            self.log(f"  - Normal: {all_results['summary']['normal']}")
            self.log("=" * 50)

            self.update_status(
                f"Selesai! {all_results['total_damage']} kerusakan "
                f"dalam {elapsed:.1f}s"
            )

            if self.api_var.get():
                self.update_status("Mengupload ke API...")
                self.log("Mengupload hasil ke server...")
                api = APIClient()
                result = api.create_video(
                    info["filename"],
                    info["filename"],
                    info.get("filesize", 0),
                )
                if result.get("status") == "error":
                    err_msg = result.get('error') or result.get('message', 'unknown')
                    self.log(f"API Error: {err_msg}")
                    self.update_status(f"API Error: {err_msg}")
                else:
                    video_id = result.get("video_id")
                    if video_id:
                        all_dets = []
                        for fr in all_results["frames"]:
                            for det in fr["detections"]:
                                all_dets.append({
                                    "frame_number": fr["frame_number"],
                                    "timestamp_sec": fr["timestamp"],
                                    "damage_type": det["damage_type"],
                                    "confidence": det["confidence"],
                                    "contour_area": det["area"],
                                    "bounding_box": json.dumps(det["bbox"]),
                                    "severity": det["severity"],
                                })

                        chunk_size = 500
                        for i in range(0, len(all_dets), chunk_size):
                            chunk = all_dets[i:i + chunk_size]
                            api.upload_detections_batch(video_id, chunk)

                        api.update_video_status(video_id, "done")
                        self.log(f"Upload ke API berhasil ({len(all_dets)} deteksi terkirim)!")
                    else:
                        self.log("API: Video ID tidak ditemukan")

            messagebox.showinfo(
                "Selesai",
                f"Analisis selesai!\n\n"
                f"Total kerusakan: {all_results['total_damage']}\n"
                f"Waktu: {elapsed:.2f} detik\n\n"
                f"Hasil disimpan di:\n{RESULTS_DIR}",
            )

        except Exception as e:
            self.log(f"ERROR: {str(e)}")
            self.update_status(f"Error: {str(e)}")
            messagebox.showerror("Error", f"Terjadi kesalahan:\n{str(e)}")

        finally:
            self.set_processing_state(False)
            self.progress["value"] = 0


def run_gui():
    root = tk.Tk()
    app = RoadCrackDetectorApp(root)
    root.mainloop()


if __name__ == "__main__":
    run_gui()
