"""Fine-tuning script (stage 3) for YOLOv8 road damage detection."""

import os
import sys

os.environ['YOLO_CONFIG_DIR'] = r'D:\KULIAH SEMESTER 5\analisi kerusakan jalan\road-detection\.config'
os.environ['ULTRALYTICS_OFFLINE'] = 'True'
from ultralytics import YOLO

def main():
    model_path = r'D:\KULIAH SEMESTER 5\analisi kerusakan jalan\perbaikan\train_v2\weights\best.pt'
    data_yaml = r'D:\KULIAH SEMESTER 5\analisi kerusakan jalan\perbaikan\data_v2.yaml'
    project_dir = r'D:\KULIAH SEMESTER 5\analisi kerusakan jalan\perbaikan'
    run_name = 'train_v3'

    print("=" * 60)
    print(f"[INFO] Memulai Fine-Tuning Tahap 3...")
    print(f"  Base Model  : {model_path}")
    print(f"  Dataset YAML: {data_yaml}")
    print(f"  Output Dir  : {os.path.join(project_dir, run_name)}")
    print("=" * 60)

    model = YOLO(model_path)

    results = model.train(
        data=data_yaml,
        epochs=15,
        imgsz=640,
        patience=6,
        batch=8,
        workers=0,
        cache=False,
        project=project_dir,
        name=run_name,
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        mosaic=1.0,
        fliplr=0.5,
        translate=0.1,
        scale=0.5,
        exist_ok=True,
        verbose=True
    )

    best_weight = os.path.join(project_dir, run_name, 'weights', 'best.pt')
    print("\n" + "=" * 60)
    print("[SUKSES] Fine-tuning train_v3 selesai!")
    print(f"[INFO] Model terbaik tersimpan di: {best_weight}")
    print("=" * 60)

if __name__ == '__main__':
    main()
