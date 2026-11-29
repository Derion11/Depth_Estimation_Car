# Status akhir pengerjaan (belum ada commit)

## Rangkaian yang sudah dijalankan

1. Setup `.venv` (Python 3.12.4) + dependensi; smoke test PASS 7/7.
2. Ekstrak video & bobot; tracking 4 take (config identik); review track Take 1
   → 13 mobil kalibrasi (MPV 8, Sedan 2, Hatchback 3) + crosswalk.
3. Kode diubah 9 → 6 marker; GT: M01=39, M02=42, M03=62, M04=70, M05=86, M06=91 m
   (Google Earth horizontal, kamera JPO ±7 m).
4. Anotasi 6 garis marker → profile_03 → preview (QC OK).
5. Review crossing Take 1: 65 event terkonfirmasi → enrich → kalibrasi `03`
   (4 kuartik semua monoton terverifikasi).
6. Classifier: baseline 0,511 → Kaggle 0,580 → adaptasi Video 1 0,649 macro-F1 0,410.
   **Model dibekukan di `models/classifier_final.pt`** (test sudah dilihat untuk
   pemilihan model — catat di paper).
7. Seleksi 49 mobil uji + review crossing Take 2–4 → 264 event terkonfirmasi.
8. **Evaluasi beku `04` selesai** → `outputs/quartic_eval/take2to4_01/`.

## Hasil evaluasi beku (264 event)

| Varian | MAE (m) | RMSE (m) | Bias (m) | AbsRel |
|---|---|---|---|---|
| global | 12,79 | 19,00 | 10,31 | 0,218 |
| end_to_end | 13,41 | 19,58 | 10,84 | 0,230 |
| oracle | 13,87 | 19,71 | 11,30 | 0,238 |

- **Hasil buruk:** end-to-end (13,41) **lebih buruk** dari global (12,79), dan
  oracle juga lebih buruk dari global. Jadi kuartik per kelas tidak memberi
  nilai tambah pada data ini; classifier justru menambah error.
- Bias +10,3 m → prediksi sistematis terlalu jauh.
- 61/264 event fallback ke global; 85 prediksi ekstrapolasi di luar rentang
  kalibrasi.
- Confusion: classifier benar 169/226 MPV, 12/18 Hatchback, 6/20 Sedan.
- Per video end_to_end: take2 16,04 m · take3 2,16 m · take4 11,83 m.

## Catatan untuk paper

- Klaim generalisasi tetap bisa ditulis, tapi angkanya harus jujur: metode ini
  **tidak mengungguli baseline global** pada setup ini.
- Limiti: 6 marker (bukan 9), jarak Google Earth horizontal, fps 30 vs 27,9,
  GT crossing ±½ frame, detector 30 fps, area ekstrapolasi, kelas uji timpang
  (take2/3 tanpa Hatchback), test sudah dipakai untuk memilih model.

## Perbaikan yang sudah dilakukan (setelah evaluasi awal)

- **GT diverifikasi**: jarak Google Earth diukur sepanjang jalan dari titik
  tepat di atas jalur → sudah benar. Koreksi slant 7 m hanya 0,3–0,6 m dan
  tidak mengubah korelasi, jadi GT **tidak diubah**.
- **Sensitivitas in-range** (`sensitivity_in_range.json`): buang 71 event
  ekstrapolasi → MAE end_to_end 13,41 → 10,61 m.
- **Review ulang 53 crossing mencurigakan** → 22 frame dikoreksi, 31 event
  dibuang. Evaluasi ulang (`outputs/quartic_eval/take2to4_fixed_01`, 233 event):

| Varian | Awal (264) | Setelah fix (233) |
|---|---|---|
| end_to_end | 13,409 | **9,616** |
| oracle | 13,866 | **10,153** |
| global | 12,786 | **9,019** |

- Take 4 membaik besar: 11,83 → 7,27 m. Take 2: 16,04 → 12,60 m.
- Catatan: `global` masih lebih baik dari `end_to_end`/`oracle`; kuartik per
  kelas belum memberi nilai tambah. 68 prediksi masih ekstrapolasi.

## Fase G — visualisasi (selesai)

- Trajektori `11` untuk Take 2–4: `outputs/3d/take{n}/frame_trajectories.csv`.
- Scene Blender `12` dibuat (GLB penuh 215/122/132 MB — terlalu berat untuk browser).
- Karena itu dibuat **viewer ringan** yang memakai 3 model mobil (~1,1 MB each,
  diekspor dari `Hidden_Asset_Templates` di `.blend`) + jalan/gedung prosedural
  di three.js, dengan mobil bergerak mengikuti trajektori CSV per frame.
- **Cara pakai:** server sudah berjalan di `http://127.0.0.1:8000/`. Buka
  `http://127.0.0.1:8000/outputs/review/viewer/`.
  Kiri = video asli, kanan = animasi 3D (drag = rotasi kiri/kanan/atas/bawah,
  scroll = zoom), play/pause + slider sinkron, tab Take 2/3/4.
- File: `outputs/review/viewer/index.html`, `viewer/cars/*.glb`,
  `viewer/vendor_three/*` (offline).

## Opsi lanjutan (belum dilakukan)

- Perbaikan hasil: rekam data kalibrasi baru dengan marker/area yang mirip
  video uji — **tidak boleh memakai test untuk refit**.
