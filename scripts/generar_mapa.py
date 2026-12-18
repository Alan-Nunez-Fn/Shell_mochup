#!/usr/bin/env python3
"""Genera un UNICO archivo index.html con el mapa y los datos embebidos.

No es necesario para usar el mapa: solo sirve para regenerarlo si cambian los CSV.
Uso: python scripts/generar_mapa.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
DATA_DIR = ROOT / "csv"
WEB_DIR = ROOT / "web"
EST = DATA_DIR / "estaciones_shell_paraguay_completado.csv"
REP = DATA_DIR / "reporte_mejores_estaciones.csv"
PUENTE = DATA_DIR / "estacion_producto.csv"
OUT = WEB_DIR / "index.html"
WEB_DIR.mkdir(parents=True, exist_ok=True)


def leer(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def haversine(lat1, lon1, lat2, lon2):
    """Distancias en km. Acepta escalares o arrays broadcast."""
    r = 6371.0088
    p1, p2 = np.radians(lat1), np.radians(lon2 * 0 + lat2)
    dp = p2 - p1
    dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def main() -> None:
    estaciones = leer(EST)
    reportes = {r["id_eess"]: r for r in leer(REP)}
    puente = leer(PUENTE)

    disponibles = {}
    for p in puente:
        if p["disponible"] == "si":
            disponibles.setdefault(p["id_eess"], []).append(p["id_producto_estándar"])

    datos = []
    for e in estaciones:
        rep = reportes[e["id_eess"]]
        prods = disponibles.get(e["id_eess"], [])
        datos.append({
            "id": e["id_eess"],
            "nombre": e["nombre"],
            "lat": float(e["latitud"]),
            "lng": float(e["longitud"]),
            "ciudad": e["ciudad"],
            "departamento": e["departamento"],
            "zona": e["zona"],
            "emblema": e["emblema"],
            "estado": e["estado"],
            "score": float(rep["score_total"]),
            "puesto": int(rep["puesto"]),
            "rating": rep["rating"],
            "precio": int(rep["precio_regular_pyg"]),
            "cobertura": len(prods),
            "productos": prods,
        })

    lat = np.array([d["lat"] for d in datos])
    lng = np.array([d["lng"] for d in datos])

    # Distancia al vecino mas cercano (excluyendose a si mismo).
    dist = haversine(lat[:, None], lng[:, None], lat[None, :], lng[None, :])
    np.fill_diagonal(dist, np.inf)
    vecino = dist.min(axis=1)
    idx = int(np.argmax(vecino))
    mayor_gap = {
        "nombre": datos[idx]["nombre"],
        "ciudad": datos[idx]["ciudad"],
        "km": round(float(vecino[idx]), 1),
    }

    # Grilla de 5 km sobre Paraguay: % de celdas con alguna Shell a <= 5 km.
    step_lat = 5 / 111.0
    step_lon = 5 / (111.0 * np.cos(np.radians(-23.5)))
    glat = np.arange(-27.8, -19.2, step_lat)
    glon = np.arange(-63.5, -54.0, step_lon)
    gx, gy = np.meshgrid(glat, glon, indexing="ij")
    gx, gy = gx.ravel(), gy.ravel()
    cubiertas = 0
    for i in range(0, len(gx), 2000):
        d = haversine(gx[i:i + 2000, None], gy[i:i + 2000, None], lat[None, :], lng[None, :])
        cubiertas += int((d.min(axis=1) <= 5).sum())
    cobertura_pct = round(cubiertas / len(gx) * 100, 1)

    mejor = max(datos, key=lambda d: d["score"])
    meta = {
        "total": len(datos),
        "mejor": f"{mejor['id']} · {mejor['nombre']} · score {mejor['score']}",
        "cobertura5km": cobertura_pct,
        "mayorGap": mayor_gap,
    }

    html = HTML_TEMPLATE.replace("__DATOS__", json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__META__", json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    OUT.write_text(html, encoding="utf-8")
    print(f"OK: {OUT.name} ({OUT.stat().st_size:,} bytes) con {len(datos)} estaciones embebidas")
    print(f"Cobertura 5 km: {cobertura_pct}% | mayor gap: {mayor_gap['km']} km en {mayor_gap['nombre']}")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Estaciones Shell Paraguay</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
  body { margin:0; font-family:Arial, sans-serif; color:#222; }
  #map { position:absolute; top:0; left:300px; right:0; bottom:0; }
  #panel { position:absolute; top:0; left:0; bottom:0; width:300px; background:#f7f7f7;
           border-right:1px solid #ccc; padding:12px; box-sizing:border-box; overflow:auto; z-index:500; }
  h1 { font-size:17px; margin:0 0 8px; }
  h2 { font-size:13px; margin:14px 0 4px; text-transform:uppercase; color:#555; }
  label { display:block; font-size:12px; margin:7px 0 2px; }
  select, input[type=text] { width:100%; padding:5px; box-sizing:border-box; font-size:13px; }
  .chk { display:flex; align-items:center; gap:6px; font-size:13px; margin:5px 0; }
  .stat { background:#fff; border:1px solid #ddd; border-radius:4px; padding:7px; margin:5px 0; font-size:12px; }
  .stat b { color:#c8102e; }
  .nota { font-size:11px; color:#666; line-height:1.4; }
  .leyenda span { display:inline-block; width:11px; height:11px; border-radius:50%; margin-right:5px; }
  @media (max-width:700px){ #panel{position:relative;width:100%;height:auto} #map{position:relative;left:0;height:70vh} }
</style>
</head>
<body>
<div id="panel">
  <h1>Shell Paraguay · estaciones</h1>
  <div class="stat">Estaciones: <b id="conteo">—</b> visibles de <span id="total"></span></div>
  <div class="stat">Mejor estación: <b id="mejor"></b></div>
  <div class="stat">Cobertura ≤5 km: <b id="cobertura"></b> del área en estudio (grilla 5 km)</div>
  <div class="stat">Mayor distancia entre vecinos: <b id="gap"></b></div>

  <h2>Filtros</h2>
  <label>Buscar nombre o ciudad</label>
  <input type="text" id="q" placeholder="Ej. Asunción, Capiatá…">
  <label>Departamento</label><select id="dpto"></select>
  <label>Zona</label><select id="zona"></select>
  <label>Emblema</label><select id="emblema"></select>
  <label>Estado</label><select id="estado"></select>
  <label>Mejores</label>
  <select id="mejores">
    <option value="0">Todas</option>
    <option value="10">Top 10</option>
    <option value="25">Top 25</option>
    <option value="50">Top 50</option>
    <option value="80">Score ≥ 80</option>
    <option value="90">Score ≥ 90</option>
  </select>

  <h2>Capas</h2>
  <div class="chk"><input type="checkbox" id="capaEst" checked> Estaciones</div>
  <div class="chk"><input type="checkbox" id="capaCalor"> Mapa de calor (cobertura)</div>
  <div class="chk"><input type="checkbox" id="capa5km"> Polígonos de 5 km</div>

  <h2>Leyenda</h2>
  <div class="leyenda" style="font-size:12px">
    <div><span style="background:#2e9e4f"></span>Score ≥ 80</div>
    <div><span style="background:#f0a500"></span>Score 60–79</div>
    <div><span style="background:#9aa0a6"></span>Score &lt; 60</div>
  </div>
  <p class="nota">Clic en un punto ver detalle. Precios y disponibilidad son datos dummy; geografía real del INE. Mapa © OpenStreetMap / HOT.</p>
</div>
<div id="map"></div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet.heat/0.2.0/leaflet-heat.js"></script>
<script>
const DATOS = __DATOS__;
const META = __META__;

const map = L.map('map').setView([-23.5, -57.5], 6);
L.tileLayer('https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png', {
  maxZoom: 19, subdomains: 'abc',
  attribution: '&copy; OpenStreetMap contributors, Tiles: &copy; HOT'
}).addTo(map);

const puntos = L.layerGroup().addTo(map);
const radios = L.layerGroup().addTo(map);
const calor = L.heatLayer([], {radius: 28, blur: 18, maxZoom: 9, max: 1});

function opciones(id, vals) {
  const sel = document.getElementById(id);
  vals.forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v === '' ? 'Todos' : v; sel.appendChild(o); });
}
opciones('dpto', ['', ...new Set(DATOS.map(d => d.departamento)).values()].sort());
opciones('zona', ['', ...new Set(DATOS.map(d => d.zona)).values()].sort());
opciones('emblema', ['', ...new Set(DATOS.map(d => d.emblema)).values()].sort());
opciones('estado', ['', ...new Set(DATOS.map(d => d.estado)).values()].sort());

document.getElementById('total').textContent = META.total;
document.getElementById('mejor').textContent = META.mejor;
document.getElementById('cobertura').textContent = META.cobertura5km + '%';
document.getElementById('gap').textContent = META.mayorGap.km + ' km (' + META.mayorGap.nombre + ')';

function color(score) { return score >= 80 ? '#2e9e4f' : score >= 60 ? '#f0a500' : '#9aa0a6'; }

function render() {
  const q = document.getElementById('q').value.toLowerCase().trim();
  const dpto = document.getElementById('dpto').value;
  const zona = document.getElementById('zona').value;
  const emblema = document.getElementById('emblema').value;
  const estado = document.getElementById('estado').value;
  const mejores = document.getElementById('mejores').value;

  let rows = DATOS.filter(d =>
    (!q || d.nombre.toLowerCase().includes(q) || d.ciudad.toLowerCase().includes(q)) &&
    (!dpto || d.departamento === dpto) && (!zona || d.zona === zona) &&
    (!emblema || d.emblema === emblema) && (!estado || d.estado === estado));

  if (mejores === '80' || mejores === '90') rows = rows.filter(d => d.score >= +mejores);
  else if (+mejores > 0) rows = [...rows].sort((a,b) => a.puesto - b.puesto).slice(0, +mejores);

  puntos.clearLayers(); radios.clearLayers();
  rows.forEach(d => {
    const popup = `<b>${d.nombre}</b><br>${d.ciudad} · ${d.departamento}<br>` +
      `Emblema: ${d.emblema} · Estado: ${d.estado}<br>` +
      `Score: <b>${d.score}</b> (puesto ${d.puesto})<br>` +
      `Precio Regular: ${d.precio} Gs. · Rating: ${d.rating}<br>` +
      `Cobertura: ${d.cobertura}/5 productos<br>${d.productos.join(', ')}`;
    if (document.getElementById('capaEst').checked) {
      L.circleMarker([d.lat, d.lng], {radius:6, color:'#fff', weight:1, fillColor:color(d.score), fillOpacity:0.9})
        .bindPopup(popup).addTo(puntos);
    }
    if (document.getElementById('capa5km').checked) {
      L.circle([d.lat, d.lng], {radius:5000, color:'#1a73e8', weight:1, fillColor:'#1a73e8', fillOpacity:0.06})
        .bindPopup(popup).addTo(radios);
    }
  });

  if (document.getElementById('capaCalor').checked) {
    calor.setLatLngs(rows.map(d => [d.lat, d.lng, 0.25 + 0.75 * d.cobertura / 5]));
    if (!map.hasLayer(calor)) map.addLayer(calor);
  } else if (map.hasLayer(calor)) map.removeLayer(calor);

  document.getElementById('conteo').textContent = rows.length;
}

['q','dpto','zona','emblema','estado','mejores','capaEst','capaCalor','capa5km'].forEach(id => {
  const el = document.getElementById(id);
  el.addEventListener(el.tagName === 'INPUT' ? 'input' : 'change', render);
});
render();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
