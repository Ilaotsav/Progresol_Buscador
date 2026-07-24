# -*- coding: utf-8 -*-
"""
geocodificar.py
---------------
Script de un solo uso: recorre data/LISTA_PROGRESOL.xlsx, convierte cada
dirección en coordenadas (latitud/longitud) usando la API gratuita de
OpenStreetMap (Nominatim), y guarda el resultado en:

    data/progresol_geocodificado.xlsx

Una vez generado ese archivo, la aplicación (app.py) lo detecta automáticamente
y lo usa para poder responder búsquedas por lugares/puntos de referencia
(ej. "cerca del Jockey Plaza"), comparando coordenadas.

USO:
    python geocodificar.py

Se puede volver a ejecutar en cualquier momento (por ejemplo si el Excel
original cambia); solo vuelve a intentar geocodificar filas que aún no
tengan coordenadas, así que interrumpirlo y reanudarlo es seguro.

Nota: Nominatim es un servicio público y gratuito con un límite de uso
de aproximadamente 1 solicitud por segundo, por lo que este proceso puede
tardar varios minutos con ~800 registros. Es normal y solo se hace una vez.
"""

import os
import time
import requests
import pandas as pd

from utils import (
    EXCEL_ORIGINAL,
    EXCEL_GEOCODIFICADO,
    cargar_excel,
)

COLUMNAS_A_GUARDAR = [
    "NombreComercial", "CelularDueño", "Direccion",
    "Provincia", "Distrito", "Departamento",
    "Latitud", "Longitud",
]

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 ProgresolBuscadorApp/1.0",
    "Accept": "application/json",
    "Accept-Language": "es",
    "From": "admin@progresol.com",
}


def geocodificar_texto(texto_direccion: str):
    """Consulta Nominatim y devuelve (lat, lon) o (None, None) si no encuentra nada."""
    params = {
        "q": texto_direccion,
        "format": "json",
        "limit": 1,
        "countrycodes": "pe",
    }
    try:
        resp = requests.get(NOMINATIM_URL, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception as e:
        print(f"   [!] Error consultando Nominatim: {e}")
    return None, None


def construir_intentos_direccion(fila) -> list:
    """
    Devuelve una lista de textos de dirección a intentar, del más específico
    al más general, para maximizar la posibilidad de encontrar coordenadas.
    """
    direccion = fila["Direccion"]
    distrito = fila["Distrito"]
    provincia = fila["Provincia"]
    departamento = fila["Departamento"]

    intentos = []
    partes_completas = [p for p in [direccion, distrito, provincia, departamento, "Peru"] if p]
    intentos.append(", ".join(partes_completas))

    partes_sin_direccion = [p for p in [distrito, provincia, departamento, "Peru"] if p]
    if partes_sin_direccion:
        intentos.append(", ".join(partes_sin_direccion))

    partes_provincia = [p for p in [provincia, departamento, "Peru"] if p]
    if partes_provincia:
        intentos.append(", ".join(partes_provincia))

    return intentos


def main():
    print("Cargando Excel original...")
    if os.path.isfile(EXCEL_GEOCODIFICADO):
        print("Ya existe un archivo geocodificado previo, se usará como base para continuar.")
        df = cargar_excel(EXCEL_GEOCODIFICADO)
    else:
        df = cargar_excel(EXCEL_ORIGINAL)

    total = len(df)
    pendientes = df["Latitud"].isna().sum()
    print(f"Total de registros: {total}. Pendientes de geocodificar: {pendientes}\n")

    procesados = 0
    for idx, fila in df.iterrows():
        if pd.notna(fila["Latitud"]) and pd.notna(fila["Longitud"]):
            continue  # ya tiene coordenadas de una corrida anterior

        intentos = construir_intentos_direccion(fila)
        lat, lon = None, None
        for texto in intentos:
            lat, lon = geocodificar_texto(texto)
            time.sleep(1)  # respetar el límite de uso de Nominatim (~1 req/seg)
            if lat is not None:
                break

        df.at[idx, "Latitud"] = lat
        df.at[idx, "Longitud"] = lon

        procesados += 1
        estado = "OK" if lat is not None else "sin coordenadas"
        print(f"[{idx + 1}/{total}] {fila['NombreComercial'][:35]:<35} -> {estado}")

        # Guardar cada 25 registros por si el proceso se interrumpe
        if procesados % 25 == 0:
            df[COLUMNAS_A_GUARDAR].to_excel(EXCEL_GEOCODIFICADO, index=False)
            print(f"   (progreso guardado en {EXCEL_GEOCODIFICADO})")

    df[COLUMNAS_A_GUARDAR].to_excel(EXCEL_GEOCODIFICADO, index=False)
    encontrados = df["Latitud"].notna().sum()
    print("\nListo.")
    print(f"Archivo generado: {EXCEL_GEOCODIFICADO}")
    print(f"Registros con coordenadas: {encontrados}/{total}")


if __name__ == "__main__":
    main()
