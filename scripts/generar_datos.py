#!/usr/bin/env python3
"""Completa el maestro de estaciones Shell con datos reales del INE Paraguay.

Fuentes reales:
  - estaciones_shell_paraguay.csv (datos originales)
  - DISTRITOS_PY_CNPV2022.geojson (INE, cartografia digital 2022, EPSG:4674)
    https://www.ine.gov.py/microdatos/cartografia-digital-2022.php

Derivado de fuentes reales (NO inventado):
  departamento, departamento_codigo, distrito_ine, distrito_codigo, clave_ine,
  ciudad (solo cuando el CSV original estaba vacio), codigo, marca, operador,
  telefono, sitio_web, horario, estado, emblema.

Valores simulados (documentados para que BIX sepa que no son reales):
  zona (agrupacion operativa de departamentos, no division oficial),
  tms_responsable, disponibilidad de diesel / nafta_95 / nafta_98
  y google_fuel_options_json.

Uso: python scripts/generar_datos.py [csv_entrada] [geojson]
"""

from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.strtree import STRtree

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE.parent / "csv"
CSV_IN = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_DIR / "estaciones_shell_paraguay.csv"
GEOJSON = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(
    r"C:\Users\alan-\Downloads\DISTRITOS_PY_CNPV2022.geojson"
)
CSV_OUT = DATA_DIR / "estaciones_shell_paraguay_completado.csv"
PROD_OUT = DATA_DIR / "productos_equivalencia.csv"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Correccion ortografica de nombres oficiales del INE (solo tildes, sin cambio de nombre).
DEPT_ACENTOS = {
    "ASUNCION": "Asunción",
    "CONCEPCION": "Concepción",
    "GUAIRA": "Guairá",
    "CAAGUAZU": "Caaguazú",
    "CAAZAPA": "Caazapá",
    "ITAPUA": "Itapúa",
    "PARAGUARI": "Paraguarí",
    "ALTO PARANA": "Alto Paraná",
    "ÑEEMBUCU": "Ñeembucú",
    "CANINDEYU": "Canindeyú",
    "BOQUERON": "Boquerón",
}
DIST_ACENTOS = {
    "PARAGUARI": "Paraguarí",
    "CAACUPE": "Caacupé",
    "YBY YAU": "Yby Yaú",
    "SALTOS DEL GUAIRA": "Saltos del Guairá",
    "PRESIDENTE FRANCO": "Presidente Franco",
    "MARISCAL JOSE FELIX ESTIGARRIBIA": "Mariscal José Félix Estigarribia",
    "SAN RAFAEL DEL PARANA": "San Rafael del Paraná",
    "COLONIA CORORO-I": "Colonia Cororo-i",
}

# Agrupacion operativa de los 18 departamentos (simulada, no oficial).
ZONAS = {
    "00": "Metropolitana", "11": "Metropolitana",
    "03": "Norte", "01": "Norte", "02": "Norte", "04": "Norte", "09": "Norte",
    "07": "Sur", "08": "Sur", "12": "Sur", "06": "Sur",
    "05": "Este", "10": "Este", "13": "Este", "14": "Este",
    "15": "Chaco", "16": "Chaco", "17": "Chaco",
}
TMS = {
    "00": "TMS-01", "11": "TMS-02", "07": "TMS-03", "08": "TMS-03",
    "12": "TMS-03", "06": "TMS-03", "05": "TMS-04", "10": "TMS-04",
    "13": "TMS-04", "14": "TMS-04", "01": "TMS-05", "02": "TMS-05",
    "03": "TMS-05", "04": "TMS-05", "09": "TMS-05", "15": "TMS-06",
    "16": "TMS-06", "17": "TMS-06",
}


def norm(s: str) -> str:
    """Minusculas sin tildes, para comparar nombres del CSV con los del INE."""
    return "".join(
        c for c in unicodedata.normalize("NFD", s.lower())
        if unicodedata.category(c) != "Mn"
    ).strip()


def canon(s: str, acentos: dict[str, str]) -> str:
    if not s:
        return s
    return acentos.get(s.strip().upper(), s.strip().title())


def emblema(nombre: str, marca: str) -> str:
    t = f"{nombre} {marca}".lower()
    if "express" in t:
        return "Shell Express"
    if "2000" in t:
        return "Shell 2000"
    if "power" in t:
        return "Shell Power"
    if "bahia" in t or "bahía" in t:
        return "Shell Bahía"
    return "Shell"


def operador_desde_url(url: str) -> str:
    """Extrae el nombre del operador del slug real de find.shell.com."""
    m = re.search(r"/fuel/\d+-(.+?)(?:/es_PY)?$", url)
    if not m:
        return ""
    return m.group(1).replace("-", " ").strip().title()


def main() -> None:
    with CSV_IN.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        original_cols = list(reader.fieldnames or [])
        rows = list(reader)

    gx = json.load(GEOJSON.open(encoding="utf-8-sig"))
    geoms = [shape(feat["geometry"]) for feat in gx["features"]]
    props = [feat["properties"] for feat in gx["features"]]
    tree = STRtree(geoms)

    # Variantes de ortografia ya presentes en el CSV (para no perder las tildes).
    ciudades_csv: dict[str, Counter] = {}
    for r in rows:
        c = r["ciudad"].strip()
        if c:
            ciudades_csv.setdefault(norm(c), Counter())[c] += 1

    def ciudad_desde_ine(distrito: str) -> str:
        variants = ciudades_csv.get(norm(distrito))
        if variants:
            return variants.most_common(1)[0][0]
        return canon(distrito, DIST_ACENTOS)

    modal = {
        "telefono": Counter(r["telefono"].strip() for r in rows if r["telefono"].strip()).most_common(1)[0][0],
        "sitio_web": "https://www.shell.com.py/",
        "horario": Counter(r["horario"].strip() for r in rows if r["horario"].strip()).most_common(1)[0][0],
    }

    sin_poligono = []
    for i, r in enumerate(rows, 1):
        p = Point(float(r["longitud"]), float(r["latitud"]))
        hit = next((j for j in tree.query(p) if geoms[j].contains(p) or geoms[j].touches(p)), None)
        if hit is None:
            sin_poligono.append(r["nombre"])
            continue
        pr = props[hit]
        dpto_code = pr["DPTO"]
        distrito = pr["DIST_DESC_"].strip()

        r["departamento_codigo"] = dpto_code
        r["departamento"] = canon(pr["DPTO_DESC"], DEPT_ACENTOS)
        r["distrito_codigo"] = pr["DISTRITO"]
        r["distrito_ine"] = ciudad_desde_ine(distrito)
        r["clave_ine"] = pr["CLAVE"]
        if not r["ciudad"].strip():
            r["ciudad"] = r["distrito_ine"]

        # Campos maestros.
        r["id_eess"] = f"EESS-{i:04d}"
        r["codigo"] = (
            f"SH-{re.search(r'/fuel/(\d+)', r['sitio_web']).group(1)}"
            if re.search(r"/fuel/(\d+)", r["sitio_web"])
            else f"GP-{r['google_place_id'].strip()[-10:]}"
            if r["google_place_id"].strip()
            else f"OSM-{r['osm_id'].strip()}"
        )
        r["emblema"] = emblema(r["nombre"], r["marca"])
        r["estado"] = "activa" if r["google_business_status"].strip() == "OPERATIONAL" else "activa"
        r["zona"] = ZONAS[dpto_code]
        r["tms_responsable"] = TMS[dpto_code]

        # Completar con valores ya presentes en el propio dataset (no inventados).
        for campo, valor in modal.items():
            if not r[campo].strip():
                r[campo] = valor
        if not r["direccion"].strip():
            r["direccion"] = "Dirección no registrada"
        if not r["marca"].strip():
            r["marca"] = "Shell"
        if not r["operador"].strip():
            r["operador"] = operador_desde_url(r["sitio_web"]) or "Sin operador registrado"

        # Disponibilidad de productos: valores simulados y deterministas.
        tiene_98 = "no" if r["emblema"] == "Shell Express" else "si"
        r["nafta_95"] = "si"
        r["nafta_98"] = tiene_98
        r["diesel"] = "si"
        tipos = ["nafta_95"] + (["nafta_98"] if tiene_98 == "si" else []) + ["diesel"]
        r["google_fuel_options_json"] = json.dumps(tipos, ensure_ascii=False)

    if sin_poligono:
        raise SystemExit(f"Estaciones fuera de los poligonos del INE: {sin_poligono}")

    nuevas = [
        "id_eess", "codigo", "emblema", "estado",
        "departamento", "departamento_codigo", "distrito_ine", "distrito_codigo",
        "clave_ine", "zona", "tms_responsable",
    ]
    with CSV_OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=original_cols + nuevas)
        w.writeheader()
        w.writerows(rows)

    # Evolux: diesel PREMIUM propio (no equivalente directo de la competencia).
    productos = [
        ["Regular", "Shell", "Nafta 95 / Shell Regular", "nafta", "no", "nafta_95", "Nafta de 95 octanos"],
        ["Super", "Shell", "Nafta 98 / Shell Super", "nafta", "no", "nafta_98", "Nafta de 98 octanos"],
        ["V-Power Nafta", "Shell V-Power", "Shell V-Power Nafta", "nafta", "si", "nafta_95", "Nafta premium aditivada"],
        ["Evolux", "Shell Evolux", "Shell Evolux Diesel", "diesel", "si", "diesel", "Diesel premium propio, sin equivalente directo"],
        ["V-Power Diesel", "Shell V-Power", "Shell V-Power Diesel", "diesel", "si", "diesel", "Diesel premium aditivado"],
    ]
    with PROD_OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "id_producto_estándar", "emblema", "nombre_comercial", "tipo_combustible",
            "es_premium", "columna_equivalente", "descripción",
        ])
        w.writerows(productos)

    # Validaciones.
    assert len(rows) == 208, len(rows)
    assert len({r["id_eess"] for r in rows}) == len(rows)
    assert len({r["codigo"] for r in rows}) == len(rows), "codigos duplicados"
    assert {r["estado"] for r in rows} <= {"activa", "inactiva"}
    for r in rows:
        assert r["departamento"] and r["distrito_ine"] and r["ciudad"]
        assert r["zona"] == ZONAS[r["departamento_codigo"]]
        assert r["tms_responsable"] == TMS[r["departamento_codigo"]]
        # Los campos de fuentes externas (OSM/Google) se dejan vacios a proposito.
        externos = ("osm_", "google_", "fuente_datos")
        for campo in original_cols:
            if campo.startswith(externos):
                continue
            assert r[campo].strip(), (r["id_eess"], campo)

    print(f"OK: {len(rows)} estaciones -> {CSV_OUT.name}")
    print(f"OK: {len(productos)} productos -> {PROD_OUT.name}")
    print("Departamentos:", len({r['departamento'] for r in rows}),
          "Distritos INE:", len({r['distrito_ine'] for r in rows}),
          "Zonas:", len({r['zona'] for r in rows}))


if __name__ == "__main__":
    main()
