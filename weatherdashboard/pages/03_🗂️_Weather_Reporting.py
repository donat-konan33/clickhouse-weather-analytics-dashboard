"""One-page HTML reporting dashboard backed by the CSV export API."""
from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

import sys
sys.path.append("/app")

from functions.api_client import APIClient


# API routes declared by the FastAPI backend (the schema operation IDs are not
# request paths).
DEPARTMENT_EXPORT = "/exports/weather_department.csv"
REGION_EXPORT = "/exports/weather_region.csv"
EXPORT_DIR = Path(__file__).resolve().parents[2] / "data" / "exports"
HTML_TEMPLATE = (
    Path(__file__).resolve().parents[1]
    / "assets"
    / "templates"
    / "weather_reporting.html"
)


def get_client() -> APIClient:
    api = st.secrets["api"]
    return APIClient(api["BASE_URL"], api["API_KEY"])


def refresh_exports() -> tuple[bytes, bytes]:
    """Fetch both current exports and atomically keep their latest copies locally."""
    client = get_client()
    department = client.download_csv(DEPARTMENT_EXPORT)
    region = client.download_csv(REGION_EXPORT)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    (EXPORT_DIR / "weather_department.csv").write_bytes(department)
    (EXPORT_DIR / "weather_region.csv").write_bytes(region)
    return department, region


def cached_exports() -> tuple[bytes, bytes] | None:
    department = EXPORT_DIR / "weather_department.csv"
    region = EXPORT_DIR / "weather_region.csv"
    if department.exists() and region.exists():
        return department.read_bytes(), region.read_bytes()
    return None


def js_text(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def prototype_html(department: bytes, region: bytes) -> str:
    """Use the supplied HTML unchanged, apart from loading current API exports."""
    source = HTML_TEMPLATE.read_text(encoding="utf-8")
    bootstrap = f"""
<script>
// Added by Streamlit: populate the original drag-and-drop report with the
// current API exports. Users can still replace them through its native picker.
(() => {{
  const toFile = (encoded, name) => {{
    const raw = atob(encoded);
    const bytes = Uint8Array.from(raw, character => character.charCodeAt(0));
    return new File([bytes], name, {{ type: 'text/csv' }});
  }};
  handleFiles([
    toFile('{js_text(department)}', 'weather_department.csv'),
    toFile('{js_text(region)}', 'weather_region.csv'),
  ]);
}})();
</script>
"""
    if "</body>" not in source:
        raise RuntimeError("Le modèle HTML Weather Reporting est invalide.")
    return source.replace("</body>", f"{bootstrap}</body>", 1)


def report_html(department: bytes, region: bytes) -> str:
    # Base64 keeps arbitrary CSV content out of the HTML/JavaScript parser.
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8">
<script src="https://cdnjs.cloudflare.com/ajax/libs/PapaParse/5.4.1/papaparse.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
:root{{--ink:#1e1b4b;--muted:#6b7280;--line:#ebe7fb;--bg:#f4f2ff}}*{{box-sizing:border-box}}body{{margin:0;color:var(--ink);font:14px/1.5 Inter,Segoe UI,sans-serif;background:var(--bg)}}
header{{color:#fff;padding:22px 26px;background:linear-gradient(120deg,#6d28d9,#2563eb 45%,#06b6d4,#10b981)}}h1{{margin:0;font-size:27px}}header p{{margin:4px 0 0;color:#e6f0ff}}main{{max-width:1450px;margin:auto;padding:16px}}.toolbar,.panel{{background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:0 7px 25px #4f46e51a}}.toolbar{{display:flex;gap:10px;flex-wrap:wrap;padding:13px;margin-top:-12px;position:relative}}label{{display:flex;flex-direction:column;font-size:11px;font-weight:700;color:var(--muted);text-transform:uppercase;gap:3px}}select,input,button{{font:inherit;border:1px solid #ddd8f7;border-radius:9px;padding:7px;background:#faf9ff;color:var(--ink)}}button,.upload{{cursor:pointer;background:#6366f1;color:#fff;border:0;font-weight:700}}.upload{{padding:8px 11px;border-radius:9px;text-transform:none;font-size:13px}}.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:11px;margin:15px 0}}.kpi{{color:white;border-radius:15px;padding:13px;background:linear-gradient(135deg,var(--a),var(--b))}}.kpi b{{display:block;font-size:24px}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:15px;margin-bottom:15px}}.panel{{padding:15px;min-width:0}}h2{{margin:0;font-size:16px}}.hint{{margin:2px 0 10px;color:var(--muted);font-size:12px}}.chart{{height:310px;position:relative}}#drop{{border:2px dashed #a5b4fc;border-radius:10px;padding:8px 11px;color:#4338ca;background:#f8f7ff;cursor:pointer}}#status{{font-size:12px;color:#eaf3ff;margin-top:8px}}@media(max-width:850px){{.grid{{grid-template-columns:1fr}}}}
</style></head><body><header><h1>🌦️ Weather Insights · France</h1><p>Rapport météo hebdomadaire — exports API ou analyse d'archives CSV</p><div id="status"></div></header><main>
<section class="toolbar"><label>Niveau<select id="level"></select></label><label>Indicateur<select id="metric"></select></label><label>Du<input id="from" type="date"></label><label>Au<input id="to" type="date"></label><label>Territoire<select id="territory"></select></label><label class="upload">📂 CSV historique<input id="files" type="file" multiple accept=".csv,text/csv" hidden></label><div id="drop">Glisser-déposer un ou deux CSV</div><button id="reset">↺ Réinitialiser</button></section>
<section class="kpis" id="kpis"></section><section class="grid"><article class="panel"><h2>Évolution</h2><p class="hint">Moyenne quotidienne de l’indicateur sélectionné.</p><div class="chart"><canvas id="trend"></canvas></div></article><article class="panel"><h2 id="rankTitle">Classement</h2><p class="hint">Moyenne par territoire sur la période.</p><div class="chart"><canvas id="rank"></canvas></div></article></section><section class="grid"><article class="panel"><h2>Amplitude thermique</h2><p class="hint">Températures minimale, moyenne et maximale.</p><div class="chart"><canvas id="thermal"></canvas></div></article><article class="panel"><h2>Conditions dominantes</h2><p class="hint">Répartition des conditions observées.</p><div class="chart"><canvas id="conditions"></canvas></div></article></section><section class="grid"><article class="panel"><h2>Par saison</h2><p class="hint">Moyenne de l’indicateur selon la saison.</p><div class="chart"><canvas id="season"></canvas></div></article><article class="panel"><h2>Par jour de semaine</h2><p class="hint">Moyenne quotidienne par jour.</p><div class="chart"><canvas id="weekday"></canvas></div></article></section></main>
<script>const seed={{department:'{js_text(department)}',region:'{js_text(region)}'}};const $=x=>document.getElementById(x),charts={{}},meta={{temperature_moyenne:['Température moyenne','°C'],temperature_maximale_moyenne:['Température maximale','°C'],temperature_minimale_moyenne:['Température minimale','°C'],humidite_moyenne:['Humidité','%'],vent_moyen:['Vent moyen','km/h'],rafale_moyenne:['Rafales','km/h'],pression_moyenne:['Pression','hPa'],precipitations_moyennes:['Précipitations','mm'],rayonnement_solaire_moyen:['Rayonnement solaire','W/m²'],indice_uv_moyen:['Indice UV',''],couverture_nuageuse_moyenne:['Couverture nuageuse','%']}};let sets={{}},level='department';
const norm=x=>String(x||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'_').replace(/^_|_$/g,'');const num=x=>{{x=String(x??'').trim().replace(',','.');return x!==''&&isFinite(x)?+x:null}};const day=x=>{{let m=String(x).match(/^(\\d{{4}})-(\\d{{2}})-(\\d{{2}})/);return m?Date.UTC(+m[1],+m[2]-1,+m[3]):null}};const fmt=x=>x==null?'—':x.toLocaleString('fr-FR',{{maximumFractionDigits:1}});const mean=a=>{{let v=a.filter(x=>x!=null);return v.length?v.reduce((s,x)=>s+x,0)/v.length:null}};const decode=s=>decodeURIComponent(escape(atob(s)));
function parse(text){{let p=Papa.parse(text,{{header:true,skipEmptyLines:'greedy',delimiter:';'}}), keys=p.meta.fields.map(norm), date=keys.indexOf('date'), dep=keys.indexOf('departement'), reg=keys.indexOf('region'), territory=dep>=0?dep:reg, nums=keys.filter((k,i)=>!['date','jour_semaine','departement','region','nom_region','code_departement','code_region','condition_dominante','icone_dominante','description_dominante'].includes(k)&&p.data.filter(r=>num(r[p.meta.fields[i]])!=null).length>.8*p.data.length);if(date<0||territory<0)throw Error('colonnes Date et territoire requises');return{{kind:dep>=0?'department':'region',nums,rows:p.data.map(r=>{{let v={{}};nums.forEach((k,i)=>v[k]=num(r[p.meta.fields[keys.indexOf(k)]]));return{{t:day(r[p.meta.fields[date]]),territory:String(r[p.meta.fields[territory]]||'').trim(),condition:r[p.meta.fields[keys.indexOf('condition_dominante')]]||'',v}}}}).filter(r=>r.t)}}}}
function load(texts){{sets={{}};texts.forEach(t=>{{let d=parse(t);sets[d.kind]=d}});level=sets.department?'department':'region';setup()}}function options(id,values,label){{$ (id).innerHTML=values.map(v=>`<option value="${{v}}">${{label(v)}}</option>`).join('')}}
function setup(){{let d=sets[level];options('level',Object.keys(sets),x=>x==='department'?'Départements':'Régions');$('level').value=level;options('metric',d.nums,x=>(meta[x]||[x.replaceAll('_',' ')])[0]);$('metric').value=d.nums.includes('temperature_moyenne')?'temperature_moyenne':d.nums[0];let ts=d.rows.map(r=>r.t),min=Math.min(...ts),max=Math.max(...ts);$('from').value=new Date(min).toISOString().slice(0,10);$('to').value=new Date(max).toISOString().slice(0,10);options('territory',['',...new Set(d.rows.map(r=>r.territory)).values()].sort(),x=>x||'Tous les territoires');$('status').textContent='✅ '+Object.entries(sets).map(([k,v])=>`${{k==='department'?'départements':'régions'}} : ${{v.rows.length}} lignes`).join(' · ');render()}}
function rows(){{let a=Date.parse($('from').value),b=Date.parse($('to').value),q=$('territory').value;return sets[level].rows.filter(r=>r.t>=a&&r.t<=b&&(!q||r.territory===q))}}function grouped(rs,key,m){{let o={{}};rs.forEach(r=>{{let k=key(r),v=r.v[m];if(v!=null)(o[k]??=[]).push(v)}});return Object.fromEntries(Object.entries(o).map(([k,v])=>[k,mean(v)]))}}function chart(id,cfg){{if(charts[id])charts[id].destroy();charts[id]=new Chart($(id),Object.assign({{options:{{responsive:true,maintainAspectRatio:false}}}},cfg))}}
function render(){{let d=sets[level],m=$('metric').value,rs=rows(), label=(meta[m]||[m.replaceAll('_',' '),''])[0],unit=(meta[m]||['',''])[1], byDay=grouped(rs,r=>new Date(r.t).toISOString().slice(0,10),m), labels=Object.keys(byDay).sort();$('kpis').innerHTML=[['📊 Observations',rs.length,'#818cf8','#4338ca'],['🌡️ Température',fmt(mean(rs.map(r=>r.v.temperature_moyenne)))+' °C','#ff9a3d','#ef4466'],['🌧️ Précipitations',fmt(mean(rs.map(r=>r.v.precipitations_moyennes)))+' mm','#38bdf8','#2563eb'],['☀️ Rayonnement',fmt(mean(rs.map(r=>r.v.rayonnement_solaire_moyen)))+' W/m²','#fbbf24','#f97316']].map(x=>`<div class="kpi" style="--a:${{x[2]}};--b:${{x[3]}}">${{x[0]}}<b>${{x[1]}}</b><small>Moyenne sur le filtre actif</small></div>`).join('');chart('trend',{{type:'line',data:{{labels,datasets:[{{label,data:labels.map(x=>byDay[x]),borderColor:'#6366f1',backgroundColor:'#6366f122',fill:true,tension:.3}}]}},options:{{scales:{{y:{{title:{{display:true,text:unit}}}}}}}}}});let rank=Object.entries(grouped(rs,r=>r.territory,m)).sort((a,b)=>b[1]-a[1]).slice(0,15);$('rankTitle').textContent='Classement · '+label;chart('rank',{{type:'bar',data:{{labels:rank.map(x=>x[0]),datasets:[{{data:rank.map(x=>x[1]),backgroundColor:'#06b6d4'}}]}},options:{{indexAxis:'y',plugins:{{legend:{{display:false}}}}}}}});let temps=['temperature_minimale_moyenne','temperature_moyenne','temperature_maximale_moyenne'].filter(x=>d.nums.includes(x));chart('thermal',{{type:'line',data:{{labels,datasets:temps.map((k,i)=>{{let g=grouped(rs,r=>new Date(r.t).toISOString().slice(0,10),k);return{{label:(meta[k]||[k])[0],data:labels.map(x=>g[x]),borderColor:['#2563eb','#f59e0b','#ef4444'][i],tension:.3}}}})}},options:{{}}}});let cond={{}};rs.forEach(r=>r.condition&&(cond[r.condition]=(cond[r.condition]||0)+1));chart('conditions',{{type:'doughnut',data:{{labels:Object.keys(cond),datasets:[{{data:Object.values(cond),backgroundColor:['#6366f1','#06b6d4','#f59e0b','#ef4444','#10b981','#ec4899']}}]}}}});let season=t=>{{let x=new Date(t).getUTCMonth()+1;return x<=2||x===12?'Hiver':x<=5?'Printemps':x<=8?'Été':'Automne'}}, s=grouped(rs,r=>season(r.t),m), ss=['Hiver','Printemps','Été','Automne'];chart('season',{{type:'bar',data:{{labels:ss,datasets:[{{data:ss.map(x=>s[x]),backgroundColor:['#60a5fa','#34d399','#fbbf24','#f97316']}}]}},options:{{plugins:{{legend:{{display:false}}}}}}}});let names=['Dim','Lun','Mar','Mer','Jeu','Ven','Sam'],w=grouped(rs,r=>new Date(r.t).getUTCDay(),m);chart('weekday',{{type:'bar',data:{{labels:names,datasets:[{{data:[0,1,2,3,4,5,6].map(x=>w[x]),backgroundColor:'#8b5cf6'}}]}},options:{{plugins:{{legend:{{display:false}}}}}}}})}}
$('level').onchange=e=>{{level=e.target.value;setup()}};['metric','from','to','territory'].forEach(x=>$(x).onchange=render);$('reset').onclick=setup;$('files').onchange=e=>readFiles([...e.target.files]);function readFiles(fs){{Promise.all(fs.map(f=>f.text())).then(load).catch(e=>alert(e.message))}}['dragover','drop'].forEach(ev=>$('drop').addEventListener(ev,e=>{{e.preventDefault();if(ev==='drop')readFiles([...e.dataTransfer.files])}}));load([decode(seed.department),decode(seed.region)]);</script></body></html>'''


st.set_page_config(page_title="Weather Reporting", page_icon="🗂️", layout="wide")
st.title("🗂️ Weather Reporting")

if st.button("Actualiser les exports API", type="primary") or cached_exports() is None:
    try:
        department_csv, region_csv = refresh_exports()
        st.success("Les exports département et région ont été téléchargés dans data/exports.")
    except (ConnectionError, RuntimeError) as exc:
        st.error(f"Impossible de télécharger les exports : {exc}")
        cached = cached_exports()
        if cached is None:
            st.stop()
        department_csv, region_csv = cached
        st.warning("Affichage de la dernière copie locale disponible.")
else:
    department_csv, region_csv = cached_exports()

components.html(prototype_html(department_csv, region_csv), height=2600, scrolling=True)
