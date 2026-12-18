#!/usr/bin/env python3
"""Tabla DUMMY de disponibilidad y precio por estacion y producto.

Los precios y la disponibilidad NO son reales: se generan de forma
determinista (semilla fija) para poder probar los informes. Las estaciones
y los productos si vienen de los archivos reales/del INE.

Uso: python scripts/generar_dummy.py
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE.parent / "csv"
EST = DATA_DIR / "estaciones_shell_paraguay_completado.csv"
PROD = DATA_DIR / "productos_equivalencia.csv"
OUT = DATA_DIR / "estacion_producto.csv"

FECHA = "2026-12-17"
MONEDA = "PYG"
PRECIO_BASE = {
    "Regular": 7200,
    "Super": 7800,
    "V-Power Nafta": 8700,
    "Evolux": 9200,
    "V-Power Diesel": 8400,
}
# Productos que no se venden en el formato Express.
NO_EXPRESS = {"Super", "V-Power Nafta", "Evolux", "V-Power Diesel"}

CAMPOS = [
    "id_eess", "codigo", "emblema_estacion", "ciudad", "departamento", "zona",
    "id_producto_estándar", "emblema_producto", "nombre_comercial",
    "disponible", "precio_pyg", "fecha_precio", "moneda", "fuente",
]


def main() -> None:
    with EST.open(encoding="utf-8-sig", newline="") as f:
        estaciones = list(csv.DictReader(f))
    with PROD.open(encoding="utf-8-sig", newline="") as f:
        productos = list(csv.DictReader(f))

    rng = random.Random(42)
    filas = []
    for e in estaciones:
        express = e["emblema"] == "Shell Express"
        for p in productos:
            pid = p["id_producto_estándar"]
            if express and pid in NO_EXPRESS:
                disponible = "no"
            elif pid == "Evolux":
                # Diesel premium propio: no esta en todas las estaciones.
                disponible = "si" if rng.random() < 0.60 else "no"
            else:
                disponible = "si"

            precio = ""
            if disponible == "si":
                # Variacion determinista de +-150 Gs. sobre el precio base.
                precio = PRECIO_BASE[pid] + rng.randint(-15, 15) * 10

            filas.append({
                "id_eess": e["id_eess"],
                "codigo": e["codigo"],
                "emblema_estacion": e["emblema"],
                "ciudad": e["ciudad"],
                "departamento": e["departamento"],
                "zona": e["zona"],
                "id_producto_estándar": pid,
                "emblema_producto": p["emblema"],
                "nombre_comercial": p["nombre_comercial"],
                "disponible": disponible,
                "precio_pyg": precio,
                "fecha_precio": FECHA,
                "moneda": MONEDA,
                "fuente": "dummy",
            })

    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(filas)

    assert len(filas) == len(estaciones) * len(productos)
    assert all(f["fuente"] == "dummy" for f in filas)
    print(f"OK: {len(filas)} filas ({len(estaciones)} estaciones x {len(productos)} productos) -> {OUT.name}")


if __name__ == "__main__":
    main()
