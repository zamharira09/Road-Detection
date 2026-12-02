import cv2
import os
from pathlib import Path
from tqdm import tqdm


class VideoProcessor:
    def __init__(self, video_path, output_dir, frame_interval=15):
        self.video_path = Path(video_path)
        self.output_dir = Path(output_dir)
        self.frame_interval = frame_interval
        self.cap = None
        self.total_frames = 0
        self.fps = 0
        self.duration = 0
        self.width = 0
        self.height = 0
        self.fourcc = None

    def open(self):
        if not self.video_path.exists():
            raise FileNotFoundError(f"Video tidak ditemukan: {self.video_path}")
        self.cap = cv2.VideoCapture(str(self.video_path))
        if not self.cap.isOpened():
            raise RuntimeError(f"Gagal membuka video: {self.video_path}")

        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.duration = self.total_frames / self.fps if self.fps > 0 else 0
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        codec = int(self.cap.get(cv2.CAP_PROP_FOURCC))
        self.fourcc = "".join(chr((codec >> 8 * i) & 0xFF) for i in range(4))
        return self

    def close(self):
        if self.cap:
            self.cap.release()

    def extract_frames(self):
        if self.cap is None:
            raise RuntimeError("Video belum dibuka. Panggil open() terlebih dahulu.")

        self.output_dir.mkdir(parents=True, exist_ok=True)
        extracted = []
        frame_count = 0

        desc = f"Extracting frames (interval={self.frame_interval})"
        pbar = tqdm(total=self.total_frames, desc=desc, unit="frame")

        while True:
            ret, frame = self.cap.read()
            if not ret:
                break

            if frame_count % self.frame_interval == 0:
                timestamp = frame_count / self.fps if self.fps > 0 else 0
                filename = f"frame_{frame_count:06d}.jpg"
                filepath = str(self.output_dir / filename)
                cv2.imwrite(filepath, frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
                extracted.append({
                    "frame_number": frame_count,
                    "timestamp": timestamp,
                    "filepath": filepath,
                    "image": frame,
                })

            frame_count += 1
            pbar.update(1)

        pbar.close()
        return extracted

    def get_info(self):
        return {
            "filename": self.video_path.name,
            "total_frames": self.total_frames,
            "fps": self.fps,
            "duration": self.duration,
            "width": self.width,
            "height": self.height,
            "codec": self.fourcc,
            "filesize": self.video_path.stat().st_size,
        }

    def create_output_video(self, frames_with_annotation, output_path):
        if not frames_with_annotation:
            return None

        h, w = frames_with_annotation[0].shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out = cv2.VideoWriter(str(output_path), fourcc, max(1.0, self.fps / self.frame_interval), (w, h))

        for f in frames_with_annotation:
            out.write(f)

        out.release()

        try:
            import subprocess
            import shutil

            ffmpeg_exe = None
            bundled = Path(__file__).resolve().parent.parent / "utils" / "ffmpeg.exe"
            venv_bin = Path(r"D:\KULIAH SEMESTER 5\analisi kerusakan jalan\training\.venv\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe")

            if bundled.exists():
                ffmpeg_exe = str(bundled)
            elif venv_bin.exists():
                ffmpeg_exe = str(venv_bin)
            else:
                try:
                    import imageio_ffmpeg
                    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
                except Exception:
                    ffmpeg_exe = shutil.which("ffmpeg")

            if ffmpeg_exe:
                temp_h264 = str(output_path).replace('.mp4', '_web.mp4')
                cmd = [
                    ffmpeg_exe, '-y', '-i', str(output_path),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-preset', 'fast', '-crf', '23',
                    '-movflags', '+faststart', temp_h264
                ]
                res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if res.returncode == 0 and Path(temp_h264).exists() and Path(temp_h264).stat().st_size > 0:
                    import os
                    os.replace(temp_h264, str(output_path))
                    print(f"[INFO] Video berhasil dikonversi ke format Web H.264: {output_path}")

            for xampp_dir in [
                r"C:\xampp\htdocs\crack-detector\web\output\results",
                r"C:\xampp\htdocs\crack-detector\output\results"
            ]:
                if Path(xampp_dir).exists():
                    dst_file = Path(xampp_dir) / Path(output_path).name
                    shutil.copy2(str(output_path), str(dst_file))
                    print(f"[INFO] Tersinkron ke XAMPP: {dst_file}")
        except Exception as e:
            print(f"[WARN] Konversi H.264 / sinkronisasi XAMPP dilewati: {e}")

        return output_path
