# Road Analysis Vision System

Sistem deteksi kerusakan jalan berbasis pengolahan citra digital. Input berupa video rekaman smartphone/dashcam motor, diproses secara offline menggunakan metode computer vision ringan tanpa AI berat.

---

## Struktur Project

```
road-detection/
├── desktop_app/                     # Aplikasi Desktop Python
│   ├── main.py                      # Entry point (CLI + GUI)
│   ├── extract_frame.py             # Ekstrak snapshot frame untuk web
│   ├── config.py                    # Konfigurasi global
│   ├── requirements.txt             # Dependencies Python
│   ├── modules/
│   │   ├── video_processor.py       # Ekstraksi frame & encode video H.264
│   │   ├── damage_detector.py       # YOLOv8 + genangan + Canny tidak rata
│   │   ├── classifier.py            # Klasifikasi jenis & tingkat keparahan
│   │   └── api_client.py            # Client untuk upload ke API
│   ├── utils/
│   │   ├── visualizer.py            # Annotasi gambar + bounding box
│   │   └── helpers.py               # Timer, file helpers, dll
│   └── gui/
│       └── app_gui.py               # GUI Desktop dengan Tkinter
├── web/                             # Website Dashboard + API
│   ├── .htaccess                    # Konfigurasi Apache
│   ├── api/
│   │   ├── config.php               # Koneksi database + CORS
│   │   ├── index.php                # Health check endpoint
│   │   ├── upload.php               # Upload video + simpan deteksi
│   │   ├── get_results.php          # Ambil hasil analisis
│   │   └── get_stats.php            # Statistik dashboard
│   ├── dashboard/
│   │   ├── index.html               # Dashboard UI (Chart.js)
│   │   ├── css/style.css            # Styling responsive
│   │   └── js/main.js               # Logic dashboard + API calls
│   └── database/
│       └── schema.sql               # MySQL schema + trigger
└── output/                          # Hasil output
    ├── frames/                      # Frame hasil ekstraksi
    └── results/                     # Frame annotasi + video + JSON
```

---

## Step-by-step Cara Menjalankan

### 1. Persiapan Database MySQL

Import schema ke database MySQL melalui phpMyAdmin atau command line:

```sql
mysql -u root -p < web/database/schema.sql
```

Schema akan membuat database `road_crack_detection` dengan tabel:
- `videos` — menyimpan informasi video
- `detections` — menyimpan hasil deteksi per frame
- `analysis_logs` — log proses analisis
- `detection_summary` — ringkasan hasil per video (lengkap dengan auto-trigger)

### 2. Konfigurasi Web API

Upload folder `web/` ke hosting cPanel atau server web (Apache + PHP + MySQL).

Edit file `web/api/config.php` dan sesuaikan kredensial database:

```php
define('DB_HOST', 'localhost');
define('DB_NAME', 'road_crack_detection');
define('DB_USER', 'root');
define('DB_PASS', 'password_anda');
```

Pastikan folder `web/uploads/` memiliki permission write (755 atau 777).

### 3. Install Python Dependencies

```bash
cd desktop_app
pip install -r requirements.txt
```

Dependencies utama: opencv-python, numpy, scikit-image, requests, Pillow, tqdm.

### 4. Menjalankan Aplikasi Desktop

#### Mode GUI (direkomendasikan):

```bash
cd desktop_app
python main.py --gui
```

Aplikasi GUI akan terbuka. Cukup klik **Browse** untuk memilih video, atur opsi analisis, lalu klik **PROSES VIDEO**.

#### Mode CLI (satu video):

```bash
python main.py video.mp4
python main.py video.mp4 --interval 30
python main.py video.mp4 --api
```

#### Mode Batch (banyak video):

```bash
python main.py --batch ./folder_video/
python main.py --batch ./folder_video/ --api
```

### 5. Opsi Command Line

| Opsi | Deskripsi |
|------|-----------|
| `video.mp4` | Path ke file video yang akan diproses |
| `--gui` | Jalankan dalam mode GUI desktop |
| `--batch DIR` | Proses semua video dalam direktori |
| `--interval N` | Interval frame (default: 15) |
| `--api` | Upload hasil ke API setelah selesai |

### 6. Akses Web Dashboard

Buka browser dan akses:

```
https://domain-anda.com/dashboard/
```

Fitur dashboard:
- Statistik real-time (total video, deteksi, confidence)
- Grafik distribusi jenis dan severity kerusakan
- Tabel daftar video dengan filter
- Detail hasil deteksi per video
- Pagination dan pencarian

---

## Alur Sistem

```
                    ┌──────────────────────┐
                    │   Input Video (MP4)   │
                    │  (smartphone/dashcam) │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │   Ekstraksi Frame    │
                    │  (tiap N frame)      │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │  Deteksi Kerusakan AI │
                    │  ─ YOLOv8 Detection  │
                    │  ─ Edge & Contour Op │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │  Contour Detection   │
                    │  ─ FindContours      │
                    │  ─ Filter by area    │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │    Klasifikasi       │
                    │  ─ Analisis geometri │
                    │  ─ Tekstur & bentuk  │
                    └──────────┬───────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
     ┌────────▼──────┐ ┌──────▼───────┐ ┌──────▼──────┐
     │  Output Frame │ │Output Video  │ │ JSON Result │
     │  + Annotasi   │ │ + Annotasi   │ │ + Metadata  │
     └───────────────┘ └──────────────┘ └──────┬──────┘
                                               │
                                    ┌──────────▼───────────┐
                                    │  Upload ke API       │
                                    │  (opsional)          │
                                    └──────────┬───────────┘
                                               │
                                    ┌──────────▼───────────┐
                                    │  Web Dashboard       │
                                    │  (monitoring pusat)  │
                                    └──────────────────────┘
```

### Detail Setiap Tahapan

1. **Input Video**: Menerima file `.mp4`, `.avi`, `.mov`, `.mkv`, `.wmv`
2. **Ekstraksi Frame**: Mengambil frame setiap interval N (default 15) untuk mengurangi jumlah frame yang diproses
3. **Deteksi Kerusakan AI**: Menggunakan model Deep Learning YOLOv8 yang telah dilatih untuk mendeteksi retak (cracks), lubang (pothole), dan jalan tidak rata secara langsung pada frame citra jalan
4. **Contour & Geometric Analysis**: Pendeteksian kontur kerusakan dan analisis geometri untuk mengestimasi area kerusakan
5. **Klasifikasi & Severity**: Penentuan jenis kerusakan serta tingkat keparahan (Ringan, Sedang, Berat) berdasarkan luas dan confidence
6. **Output**: 
   - Frame individual dengan bounding box dan label
   - Video output dengan anotasi
   - File JSON berisi metadata seluruh deteksi
7. **API Upload**: Mengirim hasil ke server untuk ditampilkan di dashboard web

---

## Klasifikasi Kerusakan

### Jenis Kerusakan

| Jenis | Warna BBox | Kriteria Geometri | Contoh |
|-------|-----------|-------------------|--------|
| **Retak** (Crack) | Merah `#FF0000` | Aspect ratio > 3, solidity < 0.9, circularity < 0.3 | Retak halus memanjang, retak rambut, retak buaya |
| **Lubang** (Pothole) | Kuning `#FFDD00` | Circularity > 0.4, area > 1000 px, extent > 0.5 | Lobang bulat/oval di permukaan jalan |
| **Tidak Rata** (Uneven) | Orange `#FFA500` | Solidity < 0.85, extent < 0.6, area > 2000 px | Gelombang, bergelombang, permukaan mengelupas |
| **Normal** | Hijau `#27AE60` | Area kecil, tidak memenuhi kriteria kerusakan | Jalan mulus tanpa cacat |

### Parameter Klasifikasi

Parameter geometri yang digunakan untuk membedakan jenis kerusakan:

| Parameter | Rumus | Fungsi |
|-----------|-------|--------|
| **Aspect Ratio** | `width / height` | Membedakan retak (memanjang) vs lubang (bulat) |
| **Extent** | `area / (w * h)` | Mengukur kepadatan area dalam bounding box |
| **Solidity** | `area / hull_area` | Mengukur tingkat kekasaran tepi kontur |
| **Circularity** | `(4π * area) / perimeter²` | Mengukur seberapa bundar suatu objek |
| **Compactness** | `perimeter² / (4π * area)` | Kebalikan circularity |

### Penentuan Severity

| Severity | Retak | Lubang | Tidak Rata |
|----------|-------|--------|------------|
| **Ringan** | Area < 3000 px | Area < 3000 px | Area < 5000 px |
| **Sedang** | Area 3000-8000 px | Area 3000-10000 px | Area 5000-15000 px |
| **Berat** | Area > 8000 px | Area > 10000 px | Area > 15000 px |

### Confidence Score

Setiap deteksi memiliki skor kepercayaan 0-1 yang dihitung berdasarkan kombinasi parameter geometri:

- **Retak**: `0.7 + (1 - circularity) * 0.3` → makin tidak bundar, makin yakin retak
- **Lubang**: `0.6 + circularity * 0.3 + (area/20000) * 0.1` → makin bundar & besar, makin yakin lubang
- **Tidak Rata**: `0.5 + (1 - solidity) * 0.3 + (area/30000) * 0.2` → makin tidak beraturan, makin yakin

---

## API Endpoints

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| GET | `api/index.php` | Health check & daftar endpoint |
| POST | `api/upload.php` | Upload video, simpan deteksi, update status |
| GET | `api/get_results.php?action=list` | Daftar semua video |
| GET | `api/get_results.php?video_id=1` | Detail video + deteksi |
| GET | `api/get_stats.php` | Statistik dashboard |

### Format Request (POST upload.php)

```json
{
    "action": "create_video",
    "filename": "jalan_001.mp4",
    "original_name": "jalan_001.mp4",
    "file_size": 52428800,
    "location": "Jl. Merdeka No. 10"
}
```

### Format Response

```json
{
    "status": "success",
    "video_id": 1,
    "message": "Video record created"
}
```

---

## Teknologi

- **Desktop App**: Python 3.10+, OpenCV, NumPy, scikit-image, Tkinter
- **API Server**: PHP 8.0+, MySQL 8.0, PDO
- **Dashboard**: HTML5, CSS3, JavaScript, Chart.js 4.4
- **Metode**: YOLOv8, Canny Edge Detection, Contour Analysis, Morphological Operations

## Lisensi

MIT License
