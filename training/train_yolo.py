import os
import sys
import argparse
from pathlib import Path

TRAIN_DIR = Path(__file__).resolve().parent
os.environ["YOLO_CONFIG_DIR"] = str(TRAIN_DIR / ".config")

import torch
from ultralytics import YOLO
PROJECT_DIR = TRAIN_DIR.parent
DATA_YAML = PROJECT_DIR / "dataset" / "dataset" / "data.yaml"

def get_device_and_batch():
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        print(f"[INFO] CUDA terdeteksi: {gpu_name}")
        return 0, 16
    else:
        print("[INFO] CUDA tidak tersedia, menggunakan CPU.")
        return "cpu", 8

def train(epochs=3, model_name="yolov8n.pt", project_name="road_damage_yolo", exp_name=None):
    if exp_name is None:
        exp_name = f"train_{epochs}epochs"

    device, batch_size = get_device_and_batch()

    print("=" * 60)
    print(f" Memulai Pelatihan YOLO: {epochs} Epochs")
    print(f" Dataset YAML : {DATA_YAML}")
    print(f" Base Model   : {model_name}")
    print(f" Device       : {device}")
    print(f" Batch Size   : {batch_size}")
    print(f" Image Size   : 640")
    print("=" * 60)

    model = YOLO(model_name)

    results = model.train(
        data=str(DATA_YAML),
        epochs=epochs,
        imgsz=640,
        batch=batch_size,
        device=device,
        project=str(TRAIN_DIR / "runs"),
        name=exp_name,
        plots=True,
        save=True,
        verbose=True,
    )

    save_dir = Path(model.trainer.save_dir)
    best_weight = save_dir / "weights" / "best.pt"
    last_weight = save_dir / "weights" / "last.pt"

    target_weight = best_weight if best_weight.exists() else last_weight
    print("\n" + "=" * 60)
    print(f"[SUKSES] Pelatihan {epochs} epoch selesai!")
    print(f"[INFO] Model tersimpan di: {target_weight}")
    print("=" * 60)

    return target_weight

def evaluate(weight_path):
    print("\n" + "=" * 60)
    print(f"[INFO] Evaluasi performa model: {weight_path}")
    print("=" * 60)

    model = YOLO(str(weight_path))
    metrics = model.val(data=str(DATA_YAML), imgsz=640, plots=True)

    print("\n" + "=" * 60)
    print(" HASIL EVALUASI MODEL (Per Kelas):")
    print("=" * 60)

    class_names = metrics.names
    p_per_class = metrics.box.p
    r_per_class = metrics.box.r
    map50_per_class = metrics.box.ap50

    print(f"{'Class':<20} {'Precision':<12} {'Recall':<12} {'mAP50':<12}")
    print("-" * 56)
    for i, cname in class_names.items():
        p = p_per_class[i] if i < len(p_per_class) else 0.0
        r = r_per_class[i] if i < len(r_per_class) else 0.0
        ap = map50_per_class[i] if i < len(map50_per_class) else 0.0
        print(f"{cname:<20} {p:<12.4f} {r:<12.4f} {ap:<12.4f}")

    print("-" * 56)
    print(f"{'All Classes (Mean)':<20} {metrics.box.mp:<12.4f} {metrics.box.mr:<12.4f} {metrics.box.map50:<12.4f}")
    print("=" * 60)

    return metrics

def test_video(weight_path, video_path=None, output_dir=None):
    if video_path is None:
        video_dir = PROJECT_DIR / "dataset" / "dataset" / "test" / "video"
        sample_videos = list(video_dir.glob("*.mp4"))
        if not sample_videos:
            print(f"[ERROR] Tidak ada video uji di {video_dir}")
            return None
        video_path = sample_videos[0]

    video_path = Path(video_path)
    if output_dir is None:
        output_dir = TRAIN_DIR / "test_results"
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 60)
    print(f"[INFO] Menguji model pada video: {video_path.name}")
    print(f"[INFO] Weight: {weight_path}")
    print("=" * 60)

    model = YOLO(str(weight_path))
    results = model.predict(
        source=str(video_path),
        conf=0.25,
        save=True,
        project=str(output_dir),
        name=video_path.stem,
        exist_ok=True,
        stream=True,
    )
    for _ in results:
        pass

    print(f"[SUKSES] Hasil prediksi video tersimpan di folder: {output_dir / video_path.stem}")
    return output_dir / video_path.stem

def main():
    parser = argparse.ArgumentParser(description="Road Damage Detection Training Script (YOLOv8)")
    parser.add_argument("--epochs", type=int, default=3, help="Jumlah epoch (default: 3 untuk dry run)")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Pretrained model (default: yolov8n.pt)")
    parser.add_argument("--eval-only", type=str, default=None, help="Path ke model .pt untuk evaluasi saja")
    parser.add_argument("--test-video", type=str, default=None, help="Path ke video uji")
    parser.add_argument("--name", type=str, default=None, help="Nama eksperimen")

    args = parser.parse_args()

    if args.eval_only:
        evaluate(args.eval_only)
    elif args.test_video:
        weight = args.name or (TRAIN_DIR / "runs" / "train_50epochs" / "weights" / "best.pt")
        test_video(weight, args.test_video)
    else:
        best_pt = train(epochs=args.epochs, model_name=args.model, exp_name=args.name)
        evaluate(best_pt)
        test_video(best_pt, args.test_video)

if __name__ == "__main__":
    main()
