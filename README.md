# Buscador de Distribuidores Progresol — versión estática (GitHub Pages)

Esta es la versión de la app que **no necesita servidor**: todo corre en el
navegador (HTML + CSS + JavaScript). Los datos vienen de `data.json`
(generado a partir de tu Excel). Por eso se puede publicar gratis en
**GitHub Pages**.

---

## 1. Qué hay en esta carpeta

```
progresol_static/
├── index.html          <- Página principal (esto es lo que se publica)
├── style.css            <- Estilos
├── script.js             <- Toda la lógica de búsqueda (antes vivía en Flask)
├── data.json              <- Tus 817 distribuidores, ya convertidos (lo usa la página)
├── excel_a_json.py         <- Script para regenerar data.json si cambias el Excel
├── geocodificar.py           <- Script opcional para habilitar "cerca de <lugar>"
├── utils.py                   <- Funciones que usa geocodificar.py
└── data/
    └── LISTA_PROGRESOL.xlsx    <- Tu Excel original
```

**Solo 4 archivos van a internet:** `index.html`, `style.css`, `script.js` y
`data.json`. El resto (`excel_a_json.py`, `geocodificar.py`, `utils.py`,
`data/`) son herramientas que corres **en tu computadora** cuando quieras
actualizar los datos; no hace falta subirlas, pero no hay problema si las
subes también (por si luego quieres regenerar `data.json` desde otra
computadora).

---

## 2. Subir el proyecto a GitHub

1. Entra a [github.com](https://github.com) e inicia sesión (o crea una cuenta gratis).
2. Click en **"New repository"** (Nuevo repositorio).
   - Nombre sugerido: `progresol-buscador`
   - Puede ser público (necesario para GitHub Pages gratis).
   - Click en **"Create repository"**.
3. En la página del repositorio recién creado, click en **"uploading an
   existing file"** (subir un archivo existente).
4. Arrastra **todos los archivos de esta carpeta** (`index.html`, `style.css`,
   `script.js`, `data.json`, y si quieres también los `.py` y la carpeta
   `data/`).
5. Baja y click en **"Commit changes"** (Confirmar cambios).

*(Alternativa por línea de comandos, si usas Git):*
```bash
cd progresol_static
git init
git add .
git commit -m "Buscador Progresol"
git branch -M main
git remote add origin https://github.com/TU-USUARIO/progresol-buscador.git
git push -u origin main
```

---

## 3. Activar GitHub Pages

1. En tu repositorio, ve a **Settings** (Configuración) → **Pages** (menú
   izquierdo).
2. En "Build and deployment" → **Source**, elige **"Deploy from a branch"**.
3. En **Branch**, elige `main` y la carpeta `/ (root)`. Click **Save**.
4. Espera 1–2 minutos. GitHub te mostrará la URL pública, algo como:

   ```
   https://TU-USUARIO.github.io/progresol-buscador/
   ```

5. Abre esa URL — tu buscador ya está en línea, listo para compartir.

---

## 4. Búsquedas por distrito/provincia/departamento

Funcionan **desde el primer momento**, sin nada adicional (ej. "Progresol en
Ate", "cerca de Chorrillos", "Progresol en Arequipa").

---

## 5. (Opcional) Habilitar búsqueda por lugares — "cerca del Jockey Plaza"

Para esto los distribuidores necesitan coordenadas. Hazlo **una vez, en tu
computadora**, antes de subir a GitHub (o cuando quieras actualizar):

```bash
pip install pandas openpyxl requests
python geocodificar.py        # tarda varios minutos, genera data/progresol_geocodificado.xlsx
python excel_a_json.py        # actualiza data.json con las coordenadas
```

Luego sube el nuevo `data.json` a GitHub (reemplaza el archivo en tu
repositorio, o vuelve a hacer `git add . && git commit && git push`).
GitHub Pages se actualiza solo en 1–2 minutos.

> Las búsquedas por lugar consultan la API de Nominatim (OpenStreetMap)
> **directamente desde el navegador de quien use la página** — no hace
> falta ningún servidor propio ni clave de API.

---

## 6. Actualizar los datos más adelante

1. Reemplaza `data/LISTA_PROGRESOL.xlsx` con tu Excel actualizado.
2. Corre `python excel_a_json.py` (y `geocodificar.py` antes, si quieres que
   los nuevos registros también tengan coordenadas).
3. Sube el nuevo `data.json` a GitHub (arrastrando el archivo de nuevo, o con
   `git push`).

---

## 7. Notas

- GitHub Pages es gratis y no tiene límite práctico de visitas para un sitio
  de este tamaño.
- Como todo corre en el navegador, cualquier persona con el link puede ver
  el contenido de `data.json` (es información pública de tus distribuidores,
  igual que estaría en una guía telefónica; no incluyas ahí datos que no
  quieras hacer públicos).
- Si más adelante quieres una versión con servidor (por ejemplo para agregar
  un panel de administración o restringir el acceso), esa es la versión
  Flask que armamos antes — se puede alojar en Render, Railway o similar.
