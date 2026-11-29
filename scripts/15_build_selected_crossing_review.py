"""Build crossing-review pages for the manually selected test vehicles."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
sel = list(csv.DictReader((ROOT / "outputs/review/selected_test_vehicles.csv").open(
    encoding="utf-8-sig", newline="")))
selected = {(r["video"], str(r["track_id"])): r["body_class_gt"] for r in sel}
fields = ["event_id", "take_id", "video_id", "pass_id", "subject_id", "group_id", "activity", "lane",
          "marker_id", "frame_idx", "timestamp_s", "track_id", "gt_distance_m",
          "foot_crossing_confirmed", "annotation_source", "notes", "setup_id", "marker_profile_sha256",
          "body_class_gt"]

for n in (2, 3, 4):
    base = ROOT / f"outputs/events/candidates_take{n}_01"
    rows = list(csv.DictReader((base / "marker_events_to_review.csv").open(encoding="utf-8-sig", newline="")))
    images = {p.name: p for p in (base / "review_images").glob("*.jpg")}
    events = []
    for r in rows:
        tid = str(r["track_id"])
        cls = selected.get((f"take{n}", tid))
        if not cls:
            continue
        key = f"_{tid}_"
        matches = [name for name in images if key in name]
        events.append({
            **{k: r.get(k, "") for k in fields if k != "body_class_gt"},
            "body_class_gt": cls,
            "image": "review_images/" + sorted(matches)[0] if matches else "",
        })
    payload = json.dumps({"events": events, "fields": fields, "video": f"take{n}"},
                         ensure_ascii=False).replace("<", "\\u003c")
    html = r'''<!doctype html><html lang="id"><head><meta charset="utf-8">
<title>Review crossing __VIDEO__</title>
<style>
 body{font-family:system-ui,sans-serif;margin:14px;color:#1f2937}
 h1{font-size:19px} .hint{background:#fef3c7;padding:8px;border-radius:6px;font-size:13px}
 .toolbar{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:1px solid #ddd;z-index:2}
 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:10px;margin-top:10px}
 .card{border:1px solid #ccc;border-radius:6px;padding:6px;background:#fafafa}
 .card img{width:100%;height:auto;background:#000} .meta{font-size:12px;margin:3px 0}
 button{padding:8px 12px;cursor:pointer;margin-right:6px}
</style></head><body>
<h1>Review crossing __VIDEO__ (__N__ event)</h1>
<p class="hint">Centang hanya jika bumper depan menyentuh garis hijau. Garis kuning = proksi bottom-center box.
Ubah frame_idx bila frame terbaik berbeda. Kelas GT sudah terisi dari hasil seleksi Anda.</p>
<div class="toolbar"><button id="allYes">Tandai semua konfirmasi</button><button id="none">Batalkan</button>
<button id="export">Unduh take__N2___events_reviewed.csv</button><span id="status"></span></div>
<div class="grid" id="grid"></div>
<script>
const D=/*__XDATA__*/; const state={};
D.events.forEach(e=>{state[e.event_id]={confirmed:false,frame:e.frame_idx,note:''};});
function esc(v){const s=String(v??'');return /[",\n\r]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s;}
function render(){const g=document.getElementById('grid');g.innerHTML='';
 D.events.forEach(e=>{const s=state[e.event_id],d=document.createElement('div');d.className='card';
  d.innerHTML=`<div class="meta"><b>${e.subject_id}</b> (${e.body_class_gt}) — ${e.marker_id} (${e.gt_distance_m} m)</div>
   <img src="${e.image}" alt="${e.event_id}"><div class="meta">frame: ${e.frame_idx} · track ${e.track_id}</div>
   <div class="meta"><label><input type="checkbox" class="cf" ${s.confirmed?'checked':''}> konfirmasi</label></div>
   <div class="meta">frame terpilih <input type="number" class="fr" value="${s.frame}"></div>
   <div class="meta">notes <input type="text" class="nt" value="${s.note.replace(/"/g,'&quot;')}"></div>`;
  d.querySelector('.cf').onchange=ev=>{s.confirmed=ev.target.checked;render();};
  d.querySelector('.fr').oninput=ev=>{s.frame=ev.target.value;};
  d.querySelector('.nt').oninput=ev=>{s.note=ev.target.value;};
  g.appendChild(d);});}
document.getElementById('allYes').onclick=()=>{Object.values(state).forEach(s=>s.confirmed=true);render();};
document.getElementById('none').onclick=()=>{Object.values(state).forEach(s=>s.confirmed=false);render();};
document.getElementById('export').onclick=()=>{
 const lines=[D.fields.join(',')]; let cnt=0;
 D.events.forEach(e=>{const s=state[e.event_id];if(s.confirmed)cnt++;
  const base={};D.fields.forEach(k=>base[k]=e[k]||'');
  base.frame_idx=s.frame;base.foot_crossing_confirmed=s.confirmed?'TRUE':'FALSE';
  base.annotation_source=s.confirmed?'manual_bumper_crossing_review':'';base.notes=s.note;
  lines.push(D.fields.map(k=>esc(base[k])).join(','));});
 const blob=new Blob(['\ufeff'+lines.join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='take__N2___events_reviewed.csv';a.click();URL.revokeObjectURL(a.href);
 document.getElementById('status').textContent='Diekspor: '+cnt+' event dikonfirmasi.';};
render();
</script></body></html>'''
    html = (html.replace("__VIDEO__", f"take{n}").replace("__N__", str(len(events)))
                .replace("__N2__", str(n)).replace("/*__XDATA__*/", payload))
    out = base / f"crossing_review_take{n}.html"
    out.write_text(html, encoding="utf-8")
    print(f"take{n}: {len(events)} events -> {out}")
