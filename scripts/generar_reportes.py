#!/usr/bin/env python3
"""Informes de 'mejores estaciones' combinando precio, rating y cobertura.

PESOS (modificables abajo): precio 40%, rating 35%, cobertura 25%.
Cada componente se normaliza a 0-100:
  precio   -> min-max invertido sobre el precio del producto Regular (comun a todas las estaciones)
  rating   -> rating/5*100 (si falta, se imputa el promedio nacional y se marca)
  cobertura-> productos disponibles / 5 * 100

IMPORTANTE: los precios son DUMMY (generar_dummy.py), por lo que los informes
son una demostracion del metodo, no un resultado de mercado real.

Uso: python scripts/generar_reportes.py
"""

from __future__ import annotations

import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
DATA_DIR = ROOT / "csv"
DOCS_DIR = ROOT / "docs"
EST = DATA_DIR / "estaciones_shell_paraguay_completado.csv"
PROD = DATA_DIR / "productos_equivalencia.csv"
PUENTE = DATA_DIR / "estacion_producto.csv"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

PESO_PRECIO = 0.40
PESO_RATING = 0.35
PESO_COBERTURA = 0.25
TOTAL_PRODUCTOS = 5


def prom(valores):
    return sum(valores) / len(valores) if valores else 0.0


def leer(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def escribir(ruta, campos, filas):
    with ruta.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)


def mejor_por(grupos, clave):
    """Devuelve (clave, mejor estacion por score_total) para cada grupo."""
    out = {}
    for k, filas in grupos.items():
        out[k] = max(filas, key=lambda r: r["score_total"]) if filas else None
    return out


def main() -> None:
    estaciones = leer(EST)
    productos = leer(PROD)
    puente = leer(PUENTE)
    n_productos = len(productos)

    por_eess = {e["id_eess"]: [] for e in estaciones}
    for p in puente:
        if p["disponible"] == "si" and p["precio_pyg"].strip():
            por_eess[p["id_eess"]].append(p)

    ratings = []
    for e in estaciones:
        try:
            ratings.append(float(e["google_rating"]))
        except (ValueError, TypeError):
            pass
    rating_promedio = prom(ratings)

    # Precio comparable: el del producto Regular (disponible en todas las estaciones).
    precios = {}
    for e in estaciones:
        disponibles = por_eess[e["id_eess"]]
        regular = next(
            (float(p["precio_pyg"]) for p in disponibles
             if p["id_producto_estándar"] == "Regular" and p["precio_pyg"].strip()),
            None,
        )
        precios[e["id_eess"]] = regular if regular is not None else prom(
            [float(p["precio_pyg"]) for p in disponibles]
        )
    pmin, pmax = min(precios.values()), max(precios.values())

    detalle = []
    for e in estaciones:
        disp = por_eess[e["id_eess"]]
        try:
            rating = float(e["google_rating"])
            estimado = "no"
        except (ValueError, TypeError):
            rating = rating_promedio
            estimado = "si"
        s_precio = 100 * (pmax - precios[e["id_eess"]]) / (pmax - pmin) if pmax > pmin else 100.0
        s_rating = rating / 5 * 100
        s_cobertura = len(disp) / n_productos * 100
        total = PESO_PRECIO * s_precio + PESO_RATING * s_rating + PESO_COBERTURA * s_cobertura
        detalle.append({
            "id_eess": e["id_eess"],
            "nombre": e["nombre"],
            "ciudad": e["ciudad"],
            "departamento": e["departamento"],
            "zona": e["zona"],
            "emblema": e["emblema"],
            "estado": e["estado"],
            "productos_disponibles": len(disp),
            "precio_regular_pyg": round(precios[e["id_eess"]]),
            "precio_promedio_pyg": round(prom([float(p["precio_pyg"]) for p in disp])),
            "rating": round(rating, 2),
            "rating_estimado": estimado,
            "score_precio": round(s_precio, 2),
            "score_rating": round(s_rating, 2),
            "score_cobertura": round(s_cobertura, 2),
            "score_total": round(total, 2),
        })

    detalle.sort(key=lambda r: (-r["score_total"], r["id_eess"]))
    for i, r in enumerate(detalle, 1):
        r["puesto"] = i
    campos_detalle = [
        "puesto", "id_eess", "nombre", "ciudad", "departamento", "zona", "emblema", "estado",
        "productos_disponibles", "precio_regular_pyg", "precio_promedio_pyg", "rating", "rating_estimado",
        "score_precio", "score_rating", "score_cobertura", "score_total",
    ]
    escribir(DATA_DIR / "reporte_mejores_estaciones.csv", campos_detalle, detalle)

    # Informe por producto.
    por_producto = []
    for p in productos:
        pid = p["id_producto_estándar"]
        filas = [x for x in puente if x["id_producto_estándar"] == pid and x["disponible"] == "si"]
        precios_p = [float(x["precio_pyg"]) for x in filas]
        mejor = min(filas, key=lambda x: float(x["precio_pyg"])) if filas else None
        por_producto.append({
            "id_producto_estándar": pid,
            "emblema": p["emblema"],
            "nombre_comercial": p["nombre_comercial"],
            "estaciones_con_producto": len(filas),
            "cobertura_pct": round(len(filas) / len(estaciones) * 100, 1),
            "precio_min_pyg": round(min(precios_p)) if precios_p else "",
            "precio_promedio_pyg": round(prom(precios_p)) if precios_p else "",
            "precio_max_pyg": round(max(precios_p)) if precios_p else "",
            "mejor_estacion": mejor["id_eess"] if mejor else "",
            "mejor_estacion_nombre": mejor["codigo"] if mejor else "",
            "mejor_precio_pyg": round(float(mejor["precio_pyg"])) if mejor else "",
        })
    escribir(DATA_DIR / "reporte_por_producto.csv", list(por_producto[0].keys()), por_producto)

    # Informes por departamento, zona y emblema.
    def agrupar(campo, ruta):
        grupos = {}
        for r in detalle:
            grupos.setdefault(r[campo], []).append(r)
        mejores = mejor_por(grupos, campo)
        filas = []
        for k, rs in sorted(grupos.items()):
            filas.append({
                campo: k,
                "estaciones": len(rs),
                "score_promedio": round(prom([r["score_total"] for r in rs]), 2),
                "precio_promedio_pyg": round(prom([r["precio_promedio_pyg"] for r in rs])),
                "rating_promedio": round(prom([r["rating"] for r in rs]), 2),
                "cobertura_promedio": round(prom([r["productos_disponibles"] for r in rs]), 2),
                "mejor_estacion": mejores[k]["id_eess"],
                "mejor_estacion_score": mejores[k]["score_total"],
            })
        filas.sort(key=lambda r: -r["score_promedio"])
        escribir(ruta, list(filas[0].keys()), filas)
        return filas

    depts = agrupar("departamento", DATA_DIR / "reporte_por_departamento.csv")
    zonas = agrupar("zona", DATA_DIR / "reporte_por_zona.csv")
    emblemas = agrupar("emblema", DATA_DIR / "reporte_por_emblema.csv")

    # Resumen en Markdown.
    lineas = [
        "# Informe de mejores estaciones Shell (Paraguay)",
        "",
        "> Los precios son **dummy**, generados con semilla fija. El metodo es real; los montos no.",
        "",
        "## Metodologia",
        "",
        f"- Precio: {PESO_PRECIO:.0%} (min-max invertido sobre el precio de Regular, comun a todas).",
        f"- Rating: {PESO_RATING:.0%} (rating de Google / 5; si falta se imputa el promedio {rating_promedio:.2f}).",
        f"- Cobertura: {PESO_COBERTURA:.0%} (productos disponibles / {n_productos}).",
        "- Score total = suma ponderada, 0 a 100.",
        "",
        "## Top 10 estaciones",
        "",
        "| Puesto | id_eess | Nombre | Ciudad | Departamento | Precio Regular (Gs) | Rating | Cobertura | Score |",
        "|---|---|---|---|---|---:|---:|---:|---:|",
    ]
    for r in detalle[:10]:
        lineas.append(
            f"| {r['puesto']} | {r['id_eess']} | {r['nombre']} | {r['ciudad']} | {r['departamento']} "
            f"| {r['precio_regular_pyg']} | {r['rating']} | {r['productos_disponibles']}/{n_productos} | {r['score_total']} |"
        )
    lineas += ["", "## Mejor estacion por producto", "", "| Producto | Cobertura | Precio min | Mejor estacion |", "|---|---:|---:|---|"]
    for r in por_producto:
        lineas.append(
            f"| {r['id_producto_estándar']} | {r['cobertura_pct']}% | {r['precio_min_pyg']} | {r['mejor_estacion']} |"
        )
    lineas += ["", "## Top 5 departamentos", "", "| Departamento | Estaciones | Score promedio | Mejor estacion |", "|---|---:|---:|---|"]
    for r in depts[:5]:
        lineas.append(f"| {r['departamento']} | {r['estaciones']} | {r['score_promedio']} | {r['mejor_estacion']} |")
    lineas += ["", "## Top 5 zonas", "", "| Zona | Estaciones | Score promedio |", "|---|---:|---:|"]
    for r in zonas[:5]:
        lineas.append(f"| {r['zona']} | {r['estaciones']} | {r['score_promedio']} |")
    (DOCS_DIR / "reporte_resumen.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")

    print(f"OK: {len(detalle)} estaciones ordenadas -> reporte_mejores_estaciones.csv")
    print(f"OK: {len(por_producto)} productos -> reporte_por_producto.csv")
    print(f"OK: resumen -> reporte_resumen.md")
    print(f"Mejor estacion: {detalle[0]['id_eess']} ({detalle[0]['nombre']}) con score {detalle[0]['score_total']}")


if __name__ == "__main__":
    main()
