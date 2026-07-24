# -*- coding: utf-8 -*-
"""
excel_a_json.py
----------------
Convierte el Excel de distribuidores en un archivo data.json que la página
estática (index.html + script.js) carga directamente, sin necesidad de
servidor ni base de datos.

USO:
    python excel_a_json.py

Por defecto busca, en este orden:
  1. data/progresol_geocodificado.xlsx   (si ya corriste geocodificar.py; incluye lat/lon)
  2. data/LISTA_PROGRESOL.xlsx           (el Excel original, sin coordenadas)

y genera:
    data.json

Vuelve a ejecutar este script cada vez que actualices el Excel (o después
de correr geocodificar.py) y luego sube/reemplaza data.json en GitHub.
"""

import json
import os
import re

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CANDIDATOS = [
    os.path.join(BASE_DIR, "data", "progresol_geocodificado.xlsx"),
    os.path.join(BASE_DIR, "data", "LISTA_PROGRESOL.xlsx"),
]
SALIDA = os.path.join(BASE_DIR, "data.json")


def formatear_celular(valor) -> str:
    s = re.sub(r"\D", "", str(valor).strip())
    if len(s) == 11 and s.startswith("51"):
        cc, num = s[:2], s[2:]
        return f"+{cc} {num[0:3]} {num[3:6]} {num[6:9]}"
    return s


def main():
    ruta = next((p for p in CANDIDATOS if os.path.isfile(p)), None)
    if ruta is None:
        raise SystemExit(
            "No se encontró ningún Excel en data/. Coloca LISTA_PROGRESOL.xlsx "
            "(o progresol_geocodificado.xlsx) dentro de la carpeta 'data'."
        )

    print(f"Leyendo: {ruta}")
    df = pd.read_excel(ruta)

    # Normalizar nombres de columnas (tolera variaciones/typos del Excel original)
    renombres = {}
    for col in df.columns:
        c = col.strip().lower()
        if "comercial" in c:
            renombres[col] = "NombreComercial"
        elif "celular" in c:
            renombres[col] = "CelularDueño"
        elif "direcc" in c:
            renombres[col] = "Direccion"
        elif "provincia" in c:
            renombres[col] = "Provincia"
        elif "distrito" in c:
            renombres[col] = "Distrito"
        elif "departamento" in c:
            renombres[col] = "Departamento"
        elif "latitud" in c:
            renombres[col] = "Latitud"
        elif "longitud" in c:
            renombres[col] = "Longitud"
    df = df.rename(columns=renombres)

    for col in ["NombreComercial", "CelularDueño", "Direccion", "Provincia", "Distrito", "Departamento"]:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("").astype(str).str.strip()

    tiene_coords = "Latitud" in df.columns and "Longitud" in df.columns

    registros = []
    for _, fila in df.iterrows():
        registro = {
            "nombreComercial": fila["NombreComercial"],
            "celular": formatear_celular(fila["CelularDueño"]),
            "direccion": fila["Direccion"],
            "distrito": fila["Distrito"],
            "provincia": fila["Provincia"],
            "departamento": fila["Departamento"],
            "lat": None,
            "lon": None,
        }
        if tiene_coords:
            lat, lon = fila.get("Latitud"), fila.get("Longitud")
            if pd.notna(lat) and pd.notna(lon):
                registro["lat"] = float(lat)
                registro["lon"] = float(lon)
        registros.append(registro)

    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(registros, f, ensure_ascii=False, indent=None)

    con_coords = sum(1 for r in registros if r["lat"] is not None)
    print(f"Listo. {len(registros)} registros escritos en {SALIDA}")
    print(f"Registros con coordenadas: {con_coords}/{len(registros)}")
    if con_coords == 0:
        print(
            "Aviso: ningún registro tiene coordenadas todavía, así que las búsquedas "
            "por lugar (ej. 'cerca del Jockey Plaza') no darán resultados hasta que "
            "corras geocodificar.py y vuelvas a generar data.json."
        )


if __name__ == "__main__":
    main()
