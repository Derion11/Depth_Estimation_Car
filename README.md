# Car Depth Pipeline

Estimasi jarak monokular mobil (MPV / Sedan / Hatchback) dari luas bounding box.
Mobil dideteksi dengan YOLOv8n, diklasifikasi dengan YOLOv8n-cls yang sudah
di-fine-tune, lalu jarak diprediksi oleh kuartik monoton per kelas yang
dikalibrasi di Video 1 dan dibekukan untuk Video 2–4.

Hasil akhir ditampilkan dalam aplikasi **side-by-side**: video asli di kiri dan
animasi 3D di kanan yang bisa diputar (drag) serta di-zoom (scroll), lengkap
dengan label kelas dan jarak tiap mobil.

## Video demo

[▶ Lihat video demo](https://github.com/user-attachments/assets/3a73f6d0-1206-410c-8e15-d47877af28cc)

## Setup

Jalankan dari root repository (Windows):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Siapkan data lokal (tidak masuk Git):

- Ekstrak `dataset-car.zip` → `data/take1.mp4` … `take4.mp4`
- Ekstrak `yolov8n.pt.zip` → `models/yolov8n.pt`
- Ekstrak `yolov8ncls.pt.zip` → `models/best.pt`

Blender 5.2 LTS hanya diperlukan untuk membuat ulang scene 3D
(`scripts/12_generate_urban_car_scene.py`).

## Menjalankan aplikasi

**Cara paling cepat — lihat hasil akhir:**

```text
outputs/review/viewer/BUKA_VIEWER_STANDALONE.bat
```

Double-click file tersebut (atau buka `index_standalone.html` dengan
Chrome/Edge). Klik **▶ Putar**; video dan animasi 3D berjalan bersamaan.

**Menjalankan ulang pipeline lengkap** (dari root repository):

```powershell
# Uji cepat semua komponen
.\.venv\Scripts\python.exe tests\test_smoke_synthetic.py

# Contoh: tracking Take 1
.\.venv\Scripts\python.exe scripts\01_track_cars.py --video data\take1.mp4 --weights models\yolov8n.pt --run-id take1_car_01

# Kalibrasi kuartik Take 1
.\.venv\Scripts\python.exe scripts\03_fit_class_quartics.py --events inputs\enriched\take1_events_confirmed_raw.csv --detections outputs\tracking\take1_car_01\detections_subject_mapped.csv --marker-ground-truth inputs\marker_ground_truth.csv --output-dir outputs\quartic_fit\take1_01

# Evaluasi beku Video 2–4
.\.venv\Scripts\python.exe scripts\04_evaluate_frozen.py --model outputs\quartic_fit\take1_01\fitted_models.json --marker-ground-truth inputs\marker_ground_truth.csv <opsi events/detections/bodyclass> --output-dir outputs\quartic_eval\take2to4_01
```

Detail metodologi dan semua perintah ada di
[PROTOKOL_PENELITIAN_MOBIL.md](PROTOKOL_PENELITIAN_MOBIL.md).

## Hasil training & evaluasi

Grafik training deteksi, kurva training classifier, confusion matrix, dan F1 score:
[docs/HASIL.md](docs/HASIL.md).

## Catatan singkat

- 6 marker: M01–M06 = 39, 42, 62, 70, 86, 91 m.
- Jarak pada animasi 3D sudah di-clamp dan dihaluskan untuk tampilan;
  angka evaluasi ilmiah ada di `outputs/quartic_eval/`.
- Model terbaik dibekukan di `models/classifier_final.pt`.
