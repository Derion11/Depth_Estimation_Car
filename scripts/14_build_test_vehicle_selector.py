"""Build an offline selector page for choosing clear test vehicles in Videos 2-4.

Shows one crop per track plus the final classifier's suggested class and the
number of crossing markers detected. The exported CSV records the user's
manual body-class ground truth for the chosen vehicles.
"""
from __future__ import annotations

import base64
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import pandas as pd


ROOT = Path(sys.argv[1])


def b64_frame(path: Path, frame_idx: int, box) -> str:
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
    ok, img = cap.read()
    cap.release()
    if not ok:
        return ""
    x1, y1 = max(0, int(box[0])), max(0, int(box[1]))
    x2, y2 = min(img.shape[1], int(box[2])), min(img.shape[0], int(box[3]))
    if x2 <= x1 or y2 <= y1:
        return ""
    ok, enc = cv2.imencode(".jpg", img[y1:y2, x1:x2], [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    return "data:image/jpeg;base64," + base64.b64encode(enc).decode("ascii") if ok else ""


videos = []
for n in (2, 3, 4):
    det = pd.read_csv(ROOT / f"outputs/tracking/take{n}_car_01/detections.csv")
    det["track_id"] = pd.to_numeric(det["track_id"], errors="coerce").astype("Int64").astype(str)
    pred = pd.read_csv(ROOT / f"outputs/bodyclass/take{n}_final/track_bodyclass_predictions.csv")
    pred["track_id"] = pd.to_numeric(pred["track_id"], errors="coerce").astype("Int64").astype(str)
    ev = pd.read_csv(ROOT / f"outputs/events/candidates_take{n}_01/marker_events_to_review.csv",
                     keep_default_na=False)
    marker_count = ev.groupby("track_id")["marker_id"].nunique().to_dict()
    entries = []
    for _, r in pred.iterrows():
        tid = str(r["track_id"])
        sub = det[det["track_id"] == tid]
        if sub.empty:
            continue
        best = sub.sort_values("A_bb_px2", ascending=False).iloc[0]
        crop = b64_frame(ROOT / f"data/take{n}.mp4", int(float(best["frame_idx"])),
                         (best["x1_px"], best["y1_px"], best["x2_px"], best["y2_px"]))
        if not crop:
            continue
        entries.append({
            "video": f"take{n}",
            "track_id": tid,
            "first": int(r["first_frame_idx"]),
            "last": int(r["last_frame_idx"]),
            "n_det": int(r["detection_rows"]),
            "markers": int(marker_count.get(tid, 0)),
            "pred": r["bodyclass_predicted_model_class"],
            "conf": round(float(r["bodyclass_confidence_raw_softmax"]), 3),
            "crop": crop,
        })
    videos.append({"video": f"take{n}", "entries": entries})
    print(f"take{n}: {len(entries)} tracks")

payload = json.dumps({"videos": videos, "classes": ["MPV", "Sedan", "Hatchback"]},
                     ensure_ascii=False).replace("<", "\\u003c")

html = r'''<!doctype html><html lang="id"><head><meta charset="utf-8">
<title>Pilih mobil uji Video 2-4</title>
<style>
 body{font-family:system-ui,sans-serif;margin:14px;color:#1f2937}
 h1{font-size:19px} h2{font-size:16px;margin-top:20px}
 .hint{background:#fef3c7;padding:8px;border-radius:6px;font-size:13px}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px}
 .card{border:1px solid #ccc;border-radius:6px;padding:6px;background:#fafafa}
 .card img{width:100%;height:120px;object-fit:contain;background:#000}
 .meta{font-size:11px;margin:3px 0} select{width:100%;font-size:12px;padding:3px}
 .chosen{outline:3px solid #16a34a} button{padding:8px 12px;cursor:pointer;margin:8px 6px 8px 0}
</style></head><body>
<h1>Pilih mobil uji yang jelas — Video 2, 3, 4</h1>
<p class="hint">Pilih <b>2-3 mobil per kelas per video</b> yang paling jelas dan punya cukup deteksi / marker.
Saran kelas dari classifier final hanya pembantu — <b>ganti sendiri</b> kalau salah. Centang = mobil dipakai untuk
review crossing &amp; evaluasi. Mobil dengan sedikit deteksi atau marker sebaiknya dilewat.</p>
<button id="export">Unduh selected_test_vehicles.csv</button>
<div id="pages"></div>
<script>
const D=/*__SEL_DATA__*/; const state={};
D.videos.forEach(v=>v.entries.forEach(e=>{state[e.video+':'+e.track_id]={pick:false,cls:''};}));
function esc(v){const s=String(v??'');return /[",\n\r]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s;}
function render(){
 const root=document.getElementById('pages'); root.innerHTML='';
 D.videos.forEach(v=>{
  const h=document.createElement('h2'); h.textContent=v.video+' — '+v.entries.length+' track'; root.appendChild(h);
  const g=document.createElement('div'); g.className='grid';
  v.entries.forEach(e=>{
   const key=v.video+':'+e.track_id, s=state[key], div=document.createElement('div');
   div.className='card'+(s.pick?' chosen':'');
   div.innerHTML=`<img src="${e.crop}" alt="${key}">
    <div class="meta">track ${e.track_id} · f${e.first}-${e.last} · ${e.n_det} deteksi · ${e.markers} marker</div>
    <div class="meta">saran: ${e.pred} (${e.conf})</div>
    <div class="meta"><label><input type="checkbox" class="pk" ${s.pick?'checked':''}> pakai</label></div>
    <select class="cl"><option value="">-- kelas GT --</option>${D.classes.map(c=>`<option ${s.cls===c?'selected':''}>${c}</option>`).join('')}</select>`;
   div.querySelector('.pk').onchange=ev=>{s.pick=ev.target.checked;render();};
   div.querySelector('.cl').onchange=ev=>{s.cls=ev.target.value;render();};
   g.appendChild(div);
  });
  root.appendChild(g);
 });
}
document.getElementById('export').onclick=()=>{
 const invalid=Object.entries(state).filter(([k,s])=>s.pick&&!s.cls);
 if(invalid.length&&!confirm(invalid.length+' mobil dipilih tanpa kelas GT. Tetap unduh?')) return;
 const lines=['video,track_id,body_class_gt,selected'];
 Object.entries(state).forEach(([k,s])=>{
  if(!s.pick) return; const [video,track_id]=k.split(':');
  lines.push([video,track_id,s.cls,'TRUE'].map(esc).join(','));
 });
 const blob=new Blob(['\ufeff'+lines.join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='selected_test_vehicles.csv';a.click();URL.revokeObjectURL(a.href);
};
render();
</script></body></html>'''
out = ROOT / "outputs/review/select_test_vehicles.html"
out.write_text(html.replace("/*__SEL_DATA__*/", payload), encoding="utf-8")
print(f"Wrote {out}")
