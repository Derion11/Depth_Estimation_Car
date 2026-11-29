"""Build a re-review page for suspicious crossing events with frame suggestions."""
from __future__ import annotations

import base64
import csv
import json
import sys
from pathlib import Path

import cv2
import pandas as pd
from PIL import Image, ImageDraw

ROOT = Path(sys.argv[1])
bad = pd.read_csv(ROOT / 'outputs/review/suspicious_crossings.csv', keep_default_na=False)
profile = pd.read_csv(ROOT / 'outputs/marker_lines/profile_03/marker_lines_setup.csv')
lines = {r['marker_id']: (float(r['x_left_px']), float(r['y_left_px']),
                         float(r['x_right_px']), float(r['y_right_px']))
         for _, r in profile.iterrows()}

entries = []
for video, g in bad.groupby('video_id'):
    cap = cv2.VideoCapture(str(ROOT / 'data' / f'{video}.mp4'))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for _, r in g.iterrows():
        mid = r['marker_id']
        x1, y1, x2, y2 = lines[mid]
        cur = int(float(r['frame_idx']))
        # Suggest frame where the subject's box bottom-center is closest to the marker line.
        det = pd.read_csv(ROOT / f'outputs/tracking/{video}_car_01/detections.csv')
        det['track_id'] = pd.to_numeric(det['track_id'], errors='coerce').astype('Int64').astype(str)
        sub = det[det['track_id'] == str(r['track_id'])]
        best_frame, best_dist = cur, 1e18
        for _, d in sub.iterrows():
            bx, by = float(d['bottom_center_x_px']), float(d['bottom_center_y_px'])
            # distance of point to segment
            dx, dy = x2-x1, y2-y1
            t = max(0, min(1, ((bx-x1)*dx + (by-y1)*dy)/(dx*dx+dy*dy)))
            px, py = x1+t*dx, y1+t*dy
            dist = ((bx-px)**2 + (by-py)**2)**0.5
            if dist < best_dist:
                best_dist, best_frame = dist, int(d['frame_idx'])
        # contact sheet: 9 frames around current and suggested
        cand = sorted(set([cur, best_frame] + [cur+i for i in (-12,-8,-4,4,8,12)]))
        cand = [f for f in cand if 0 <= f < total]
        thumbs = []
        for f in cand:
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, im = cap.read()
            if not ok: continue
            cv2.line(im, (int(x1),int(y1)), (int(x2),int(y2)), (0,255,0), 2)
            cv2.putText(im, f'f{f}', (10,28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,255), 2)
            im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
            p = Image.fromarray(im); p.thumbnail((420,240)); thumbs.append((f,p.copy()))
        sheet = Image.new('RGB',(420*3,270*((len(thumbs)+2)//3)),'white')
        dr = ImageDraw.Draw(sheet)
        for k,(f,im) in enumerate(thumbs):
            x=(k%3)*420; y=(k//3)*270
            sheet.paste(im,(x,y))
            dr.text((x+4,y+244), f'frame {f}', fill='black')
        out_png = ROOT/'outputs/review'/f'fix_{video}_{r["event_id"].replace(":","_")}.jpg'
        sheet.save(out_png, quality=90)
        entries.append({
            'event_id': r['event_id'], 'video': video, 'track_id': str(r['track_id']),
            'marker_id': mid, 'gt': float(r['gt_distance_m']), 'cur_frame': cur,
            'suggest_frame': best_frame, 'cur_area': float(r['A_bb_px2']),
            'ref_area': float(r['ref_area']), 'image': 'data:image/jpeg;base64,'+base64.b64encode(out_png.read_bytes()).decode('ascii'),
        })
    cap.release()

payload = json.dumps({'entries': entries}, ensure_ascii=False).replace('<','\\u003c')
html = r'''<!doctype html><html lang="id"><head><meta charset="utf-8"><title>Perbaiki crossing mencurigakan</title>
<style>
 body{font-family:system-ui,sans-serif;margin:14px}
 .hint{background:#fef3c7;padding:8px;border-radius:6px;font-size:13px}
 .card{border:1px solid #ccc;border-radius:6px;padding:8px;margin-bottom:12px;max-width:1300px}
 img{width:100%;height:auto} button{padding:8px 12px;cursor:pointer;margin:6px}
 input{width:100px;padding:4px}
</style></head><body>
<h1>Perbaiki crossing mencurigakan (__N__ event)</h1>
<p class="hint">Garis hijau = garis marker. <b>frame saat ini</b> sering salah (misal box yang sama dipakai untuk beberapa marker).
<b>Saran frame</b> dihitung otomatis dari titik bottom-center box terdekat ke garis. Pilih frame yang benar dari contact sheet,
atau centang <b>buang</b> kalau crossing memang tidak terlihat.</p>
<button id="export">Unduh crossing_fixes.csv</button>
<div id="root"></div>
<script>
const D=/*__FIXES__*/; const state={};
D.entries.forEach(e=>{state[e.event_id]={frame:e.suggest_frame,drop:false};});
function esc(v){const s=String(v??'');return /[",\n\r]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s;}
function render(){const root=document.getElementById('root');root.innerHTML='';
 D.entries.forEach(e=>{const s=state[e.event_id],d=document.createElement('div');d.className='card';
  d.innerHTML=`<div><b>${e.video} / ${e.track_id} / ${e.marker_id}</b> (${e.gt} m) — luas ${e.cur_area.toFixed(0)} vs referensi ${e.ref_area.toFixed(0)}</div>
   <div>frame saat ini: ${e.cur_frame} · saran: ${e.suggest_frame}</div>
   <img src="${e.image}" alt="${e.event_id}">
   <div>frame terpilih <input type="number" class="fr" value="${s.frame}">
    <label><input type="checkbox" class="dp" ${s.drop?'checked':''}> buang event ini</label></div>`;
  d.querySelector('.fr').oninput=ev=>{s.frame=ev.target.value;};
  d.querySelector('.dp').onchange=ev=>{s.drop=ev.target.checked;};
  root.appendChild(d);});}
document.getElementById('export').onclick=()=>{
 const lines=['event_id,frame_idx,drop'];
 D.entries.forEach(e=>{const s=state[e.event_id];lines.push([e.event_id,s.frame,s.drop?'TRUE':'FALSE'].map(esc).join(','));});
 const blob=new Blob(['\ufeff'+lines.join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='crossing_fixes.csv';a.click();URL.revokeObjectURL(a.href);
};
render();
</script></body></html>'''
out = ROOT/'outputs/review/crossing_fix_review.html'
out.write_text(html.replace('__N__',str(len(entries))).replace('/*__FIXES__*/',payload), encoding='utf-8')
print(f'Wrote {out} with {len(entries)} events')
