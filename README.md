# Analisis Kerusakan Jalan (Road Damage Detection)

Sistem deteksi dan klasifikasi kerusakan jalan berbasis **YOLOv8** dan pengolahan citra digital (OpenCV) untuk mendeteksi **lubang (`pothole`)**, **retak (`cracks`)**, dan **jalan tidak rata (`tidak rata`)** dari rekaman video, dilengkapi aplikasi desktop Python serta dashboard monitoring web (PHP + MySQL + Chart.js).

## Struktur Repository

```text
.
├── training/
│   └── train_yolo.py            # Skrip training, evaluasi, dan uji video YOLOv8
├── perbaikan/
│   ├── data_v2.yaml             # Konfigurasi dataset fine-tuning
│   └── train_v3.py              # Skrip fine-tuning model tahap lanjut
└── road-detection/              # Aplikasi Desktop + Web API + Dashboard
    ├── README.md                # Dokumentasi lengkap arsitektur & cara menjalankan aplikasi
    ├── desktop_app/             # Aplikasi Desktop Python (CLI & GUI Tkinter) + model best.pt
    └── web/                     # Backend API (PHP + MySQL) & Dashboard (HTML/CSS/JS)
```

Dokumentasi detail instalasi, alur sistem, parameter geometri, schema database, dan endpoint API tersedia di [`road-detection/README.md`](road-detection/README.md).

## Dataset

Folder `dataset/` tidak disertakan di repository ini karena ukurannya besar (~723 MB).

- **Sumber Dataset:** *potholes, cracks and openmanholes (Road Hazards)* oleh Sabid Rahman di Kaggle:
  - https://www.kaggle.com/datasets/sabidrahman/pothole-cracks-and-openmanhole
  - Alternatif pencarian: https://www.kaggle.com/datasets/sabidrahman/potholes-cracks-and-openmanholes-road-hazards
- **Penyesuaian Lokal:** Pada pelatihan proyek ini, kelas ke-2 (`open_manhole`) dipetakan ulang menjadi `tidak rata` pada `data.yaml`, sehingga 3 kelas deteksi yang digunakan adalah `0: pothole`, `1: cracks`, dan `2: tidak rata`.

Setelah mengunduh dataset, letakkan pada `dataset/dataset/` dengan struktur:

```text
dataset/
└── dataset/
    ├── data.yaml
    ├── train/ (images/, labels/)
    ├── valid/ (images/, labels/)
    └── test/  (images/, video/)
```

## Catatan Menjalankan Aplikasi

1. Buat virtual environment Python dan install dependensi (termasuk `ultralytics`, `torch`, serta `road-detection/desktop_app/requirements.txt`).
2. `ffmpeg.exe` tidak disertakan di repo karena melebihi batas ukuran file GitHub (100 MB). `video_processor.py` otomatis menggunakan `imageio-ffmpeg` (disarankan install `pip install imageio-ffmpeg`) atau `ffmpeg` di sistem `PATH` untuk konversi output video ke H.264.
3. Import database dari `road-detection/web/database/schema.sql` dan sesuaikan `road-detection/web/api/config.php` bila menggunakan dashboard web.
