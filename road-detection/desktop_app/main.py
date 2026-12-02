import sys
import argparse
import json
import cv2
from pathlib import Path

from modules.video_processor import VideoProcessor
from modules.damage_detector import DamageDetector
from modules.classifier import DamageClassifier
from modules.api_client import APIClient
from utils.visualizer import Visualizer
from utils.helpers import (
    Timer, save_json_result, format_duration,
    get_video_files, resize_if_large,
)
from config import *


def process_video(video_path, options=None):
    if options is None:
        options = {}

    timer = Timer().start()

    frame_interval = options.get("frame_interval", FRAME_INTERVAL)
    api_upload = options.get("api", ENABLE_API_UPLOAD)

    print(f"[INFO] Memproses video: {Path(video_path).name}")
    print(f"[INFO] Interval frame: {frame_interval}")

    processor = VideoProcessor(video_path, FRAMES_DIR, frame_interval)
    processor.open()
    info = processor.get_info()

    print(f"[INFO] Resolusi: {info['width']}x{info['height']}")
    print(f"[INFO] FPS: {info['fps']:.2f}, Durasi: {format_duration(info['duration'])}")
    print(f"[INFO] Total frame: {info['total_frames']}")

    extracted = processor.extract_frames()
    print(f"[INFO] Frame terekstrak: {len(extracted)}")
    processor.close()

    detector = DamageDetector(
        min_area=MIN_CONTOUR_AREA,
        max_area=MAX_CONTOUR_AREA,
    )
    classifier = DamageClassifier()
    visualizer = Visualizer()

    results = {
        "video_info": info,
        "frames": [],
        "summary": {"retak": 0, "lubang": 0, "tidak_rata": 0, "normal": 0, "tidak_teridentifikasi": 0},
        "total_damage": 0,
    }
    annotated_frames = []

    for i, frame_data in enumerate(extracted):
        print(f"[PROGRESS] Frame {i+1}/{len(extracted)}", end="\r")

        image = frame_data["image"]

        damage_regions, edge_map = detector.detect_damage(image)

        classifications = []
        frame_detections = []
        for region in damage_regions:
            cls = classifier.classify(region, image)
            classifications.append(cls)
            results["summary"][cls["damage_type"]] += 1
            frame_detections.append({
                "bbox": region["bbox"],
                "area": region["area"],
                "perimeter": region["perimeter"],
                **cls,
            })

        annotated = visualizer.draw_detections(image, damage_regions, classifications)

        cv2.putText(annotated,
                    f"Frame: {frame_data['frame_number']} | Deteksi: {len(damage_regions)}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        result_path = str(RESULTS_DIR / f"result_{frame_data['frame_number']:06d}.jpg")
        cv2.imwrite(result_path, annotated)

        annotated_frames.append(annotated)

        results["frames"].append({
            "frame_number": frame_data["frame_number"],
            "timestamp": frame_data["timestamp"],
            "detections": frame_detections,
            "result_path": result_path,
        })

    results["total_damage"] = sum(
        v for k, v in results["summary"].items()
        if k not in ("normal", "tidak_teridentifikasi")
    )

    print(f"\n[DONE] Frame selesai diproses")

    output_video = str(RESULTS_DIR / f"{Path(video_path).stem}_annotated.mp4")
    processor.create_output_video(annotated_frames, output_video)
    print(f"[INFO] Video output: {output_video}")

    json_path = str(RESULTS_DIR / f"{Path(video_path).stem}_results.json")
    save_json_result(results, json_path)
    print(f"[INFO] Hasil JSON: {json_path}")

    elapsed = timer.stop()

    print("=" * 50)
    print(f"  ANALISIS SELESAI dalam {elapsed:.2f} detik")
    print(f"  Total kerusakan terdeteksi: {results['total_damage']}")
    print(f"    - Retak       : {results['summary']['retak']}")
    print(f"    - Lubang      : {results['summary']['lubang']}")
    print(f"    - Tidak Rata  : {results['summary']['tidak_rata']}")
    print(f"    - Normal      : {results['summary']['normal']}")
    print("=" * 50)

    if api_upload:
        print("[INFO] Mengupload ke API...")
        api = APIClient()
        result = api.create_video(
            info["filename"], info["filename"], info.get("filesize", 0),
        )
        if result.get("status") != "error":
            video_id = result.get("video_id")
            if video_id:
                all_dets = []
                for fr in results["frames"]:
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
                print(f"[INFO] Upload ke API berhasil ({len(all_dets)} deteksi terkirim)")
        else:
            err_msg = result.get('error') or result.get('message', 'unknown error')
            print(f"[WARN] API: {err_msg}")

    return results


def batch_process(directory, options=None):
    video_files = get_video_files(directory)
    if not video_files:
        print(f"[ERROR] Tidak ada file video di: {directory}")
        return

    print(f"[INFO] Ditemukan {len(video_files)} video")
    all_results = []

    for vf in video_files:
        print(f"\n{'='*50}")
        print(f"[BATCH] Memproses: {vf.name}")
        print(f"{'='*50}")
        result = process_video(str(vf), options)
        all_results.append(result)

    summary_path = RESULTS_DIR / "batch_summary.json"
    save_json_result({
        "total_videos": len(all_results),
        "results": all_results,
    }, str(summary_path))
    print(f"\n[BATCH] Ringkasan batch: {summary_path}")

    return all_results


def main():
    parser = argparse.ArgumentParser(
        description="Sistem Deteksi Kerusakan Jalan - Pengolahan Citra Digital",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Contoh penggunaan:
  python main.py video.mp4
  python main.py video.mp4 --interval 30
  python main.py --batch ./videos/ --api
  python main.py --gui
        """,
    )

    parser.add_argument("video", nargs="?", help="Path ke file video")
    parser.add_argument("--gui", action="store_true", help="Jalankan GUI desktop")
    parser.add_argument("--batch", metavar="DIR", help="Proses semua video dalam direktori")
    parser.add_argument("--interval", type=int, default=FRAME_INTERVAL, help=f"Interval frame (default: {FRAME_INTERVAL})")
    parser.add_argument("--api", action="store_true", help="Upload hasil ke API")

    args = parser.parse_args()

    options = {
        "frame_interval": args.interval,
        "api": args.api,
    }

    if args.gui:
        from gui.app_gui import run_gui
        run_gui()
    elif args.batch:
        batch_process(args.batch, options)
    elif args.video:
        process_video(args.video, options)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
