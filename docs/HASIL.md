# Hasil Training & Evaluasi

## 1. Model deteksi (YOLO, kelas `car`)

Grafik training berasal dari Ultralytics Platform (`darrell-tampake/objcar`).
Sumbu x = epoch, sumbu y = metrik pada validation set.

| Metrik | Grafik | Keterangan |
|---|---|---|
| mAP50-95(B) | ![mAP50-95](detection/map50_95.png) | Turun di awal, pulih dan stabil di kisaran **~0,80** menjelang epoch 24. |
| Precision(B) | ![precision](detection/precision.png) | Naik ke **~0,95** di akhir training. |
| Recall(B) | ![recall](detection/recall.png) | Naik ke **~0,91** setelah epoch 15. |
| Learning rate | ![lr](detection/lr.png) | Warm-up ke 0,001 lalu menurun. |

> Catatan: grafik ini adalah hasil training deteksi dari platform Ultralytics.
> Pipeline di repository ini memakai bobot hasil training tersebut untuk
> mendeteksi mobil (COCO class id 2).

### Confusion matrix & F1 deteksi (validasi lokal)

Dihitung dengan `yolo detect val` pada split val `ultralytics_detection_4videos.zip`
(8 gambar, 75 instance `car`), `imgsz=1280`, `conf=0.05`.

| Metrik | Nilai |
|---|---:|
| Precision | 0,984 |
| Recall | 0,836 |
| F1 | 0,904 |
| mAP50 | 0,926 |
| mAP50-95 | 0,744 |

Confusion matrix penuh 80 kelas COCO:

![Confusion matrix deteksi](detection/confusion_matrix.png)

![Confusion matrix deteksi normalized](detection/confusion_matrix_normalized.png)

Kurva F1 deteksi:

![Box F1 curve](detection/BoxF1_curve.png)

> **Peringatan:** label di `ultralytics_detection_4videos.zip` adalah box hasil
> deteksi (pseudo-label), jadi ini **bukan validasi independen**. Angka di atas
> mengukur konsistensi model terhadap pseudo-label tersebut, bukan akurasi
> sebenarnya pada label manual.

## 2. Model klasifikasi body type (MPV / Sedan / Hatchback)

Fine-tune terakhir memakai 1.080 crop berlabel manual dari Video 1 + validation
dari dataset Kaggle, 11 epoch, `imgsz=224`.

### Kurva training

![Kurva loss dan akurasi](classification/results.png)

### Confusion matrix (Validation)

![Confusion matrix](classification/confusion_matrix.png)

![Confusion matrix normalized](classification/confusion_matrix_normalized.png)

### Confusion matrix (test Video 2–4, label manual)

Evaluasi dilakukan dengan `scripts/09_score_classifier_review.py` terhadap 131
crop berlabel manual. Baris = kelas ground truth, kolom = prediksi.

| GT \ Prediksi | MPV | Sedan | Hatchback |
|---|---:|---:|---:|
| **MPV** | 77 | 19 | 4 |
| **Sedan** | 2 | 6 | 3 |
| **Hatchback** | 12 | 6 | 2 |

### Per-class precision / recall / F1

| Kelas | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| MPV | 0,846 | 0,770 | **0,806** | 100 |
| Sedan | 0,194 | 0,545 | **0,286** | 11 |
| Hatchback | 0,222 | 0,100 | **0,138** | 20 |

**Accuracy:** 0,649 · **Macro-F1:** 0,410

### Perbandingan tiga kandidat model

| Model | Accuracy | Macro-F1 |
|---|---:|---:|
| Baseline (checkpoint awal) | 0,511 | 0,261 |
| Fine-tune Kaggle | 0,580 | 0,321 |
| Adaptasi Video 1 (final) | **0,649** | **0,410** |

Model final dibekukan di `models/classifier_final.pt`.

> Batasan: model masih bias ke MPV dan lemah pada Sedan/Hatchback. Metrik test
> sudah dipakai untuk memilih model, sehingga tidak lagi sepenuhnya *untouched*.
> Ini harus dinyatakan dalam laporan.

## 3. Evaluasi estimasi jarak (Video 2–4)

Ringkasan hasil setelah perbaikan crossing (`outputs/quartic_eval/take2to4_fixed_01/`,
233 event):

| Varian | MAE | RMSE |
|---|---:|---:|
| Global | 9,02 m | 12,15 m |
| End-to-end | 9,62 m | 12,72 m |
| Oracle | 10,15 m | 13,09 m |

Kuartik per kelas belum mengungguli baseline global pada data ini.
Untuk visualisasi, jarak di animasi 3D sudah di-clamp dan dihaluskan;
angka evaluasi ilmiah tetap memakai tabel di atas.
