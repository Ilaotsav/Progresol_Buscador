# -*- coding: utf-8 -*-
"""
utils.py
--------
Funciones compartidas entre app.py y geocodificar.py:
- Normalización de texto (minúsculas, sin tildes) para búsquedas robustas.
- Carga y limpieza del Excel de distribuidores.
- Cálculo de distancia entre coordenadas (fórmula de Haversine).
- Formateo de número celular.

Editar aquí si cambian los nombres de columnas del Excel o las reglas de limpieza.
"""

import os
import re
import unicodedata
from math import radians, sin, cos, sqrt, atan2

import pandas as pd

# ---------------------------------------------------------------------------
# Rutas de archivos (fácil de cambiar si el Excel se mueve o se renombra)
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_ORIGINAL = os.path.join(BASE_DIR, "data", "LISTA_PROGRESOL.xlsx")
EXCEL_GEOCODIFICADO = os.path.join(BASE_DIR, "data", "progresol_geocodificado.xlsx")

# Nombres de columnas tal como vienen en el Excel original.
# (Se detectó que el archivo trae "NombatereComercial" y "Direccion" sin tilde;
#  aquí las mapeamos a nombres limpios para usar en todo el proyecto).
COLUMNAS_ORIGINALES = {
    "NombatereComercial": "NombreComercial",
    "CelularDueño": "CelularDueño",
    "Direccion": "Direccion",
    "Provincia": "Provincia",
    "Distrito": "Distrito",
    "Departamento": "Departamento",
}


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes/ñ especiales, espacios limpios."""
    if texto is None:
        return ""
    texto = str(texto).strip()
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    texto = texto.lower()
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def formatear_celular(valor) -> str:
    """Convierte 51987654321 -> '+51 987 654 321'. Si no calza el formato, lo devuelve tal cual."""
    s = str(valor).strip()
    s = re.sub(r"\D", "", s)  # solo dígitos
    if len(s) == 11 and s.startswith("51"):
        cc, num = s[:2], s[2:]
        return f"+{cc} {num[0:3]} {num[3:6]} {num[6:9]}"
    return s


def cargar_excel(path: str) -> pd.DataFrame:
    """Carga el Excel de distribuidores y devuelve un DataFrame limpio y normalizado."""
    df = pd.read_excel(path)

    # Renombrar columnas conocidas si existen (tolera pequeñas variaciones)
    renombres = {}
    for col in df.columns:
        col_norm = normalizar(col)
        if "comercial" in col_norm:
            renombres[col] = "NombreComercial"
        elif "celular" in col_norm:
            renombres[col] = "CelularDueño"
        elif "direccion" in col_norm:
            renombres[col] = "Direccion"
        elif "provincia" in col_norm:
            renombres[col] = "Provincia"
        elif "distrito" in col_norm:
            renombres[col] = "Distrito"
        elif "departamento" in col_norm:
            renombres[col] = "Departamento"
    df = df.rename(columns=renombres)

    columnas_esperadas = [
        "NombreComercial", "CelularDueño", "Direccion",
        "Provincia", "Distrito", "Departamento",
    ]
    for col in columnas_esperadas:
        if col not in df.columns:
            df[col] = ""

    # Rellenar vacíos
    for col in ["NombreComercial", "Direccion", "Provincia", "Distrito", "Departamento"]:
        df[col] = df[col].fillna("").astype(str).str.strip()

    # Columnas normalizadas (para búsqueda insensible a tildes/mayúsculas)
    for col in ["NombreComercial", "Direccion", "Provincia", "Distrito", "Departamento"]:
        df[f"_{col}_norm"] = df[col].apply(normalizar)

    # Celular formateado para mostrar
    df["CelularFormateado"] = df["CelularDueño"].apply(formatear_celular)

    # Si el archivo ya trae coordenadas (por ejemplo el geocodificado), conservarlas
    if "Latitud" not in df.columns:
        df["Latitud"] = pd.NA
    if "Longitud" not in df.columns:
        df["Longitud"] = pd.NA

    return df


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Distancia en kilómetros entre dos coordenadas."""
    R = 6371.0
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c


def existe_geocodificado() -> bool:
    return os.path.isfile(EXCEL_GEOCODIFICADO)


def excel_activo() -> str:
    """Devuelve la ruta del Excel que la app debe usar: el geocodificado si existe, si no el original."""
    return EXCEL_GEOCODIFICADO if existe_geocodificado() else EXCEL_ORIGINAL
