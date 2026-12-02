import os
import json
import time
import cv2
from pathlib import Path


class Timer:
    def __init__(self):
        self.start_time = None
        self.elapsed = 0

    def start(self):
        self.start_time = time.time()
        return self

    def stop(self):
        if self.start_time:
            self.elapsed = time.time() - self.start_time
        return self.elapsed

    def reset(self):
        self.start_time = None
        self.elapsed = 0

    def get_ms(self):
        return int(self.elapsed * 1000)


def save_json_result(data, filepath):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, default=str)


def load_json_result(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def format_filesize(size_bytes):
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def format_duration(seconds):
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def get_video_files(directory):
    exts = (".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv", ".m4v")
    return sorted(
        [f for f in Path(directory).iterdir() if f.suffix.lower() in exts]
    )


def ensure_dir(path):
    Path(path).mkdir(parents=True, exist_ok=True)
    return path


def resize_if_large(image, max_width=1280):
    h, w = image.shape[:2]
    if w > max_width:
        scale = max_width / w
        new_w = max_width
        new_h = int(h * scale)
        return cv2.resize(image, (new_w, new_h))
    return image
