from pathlib import Path
import pandas as pd
import json

print('cwd', Path('.').resolve())
p = Path('data/progresol_geocodificado.xlsx')
print('geocoded exists', p.exists())
if p.exists():
    df = pd.read_excel(p)
    print('rows geocoded', len(df))
    print('coords lat count', df['Latitud'].notna().sum())
    print('coords lon count', df['Longitud'].notna().sum())
q = Path('data.json')
print('data.json exists', q.exists())
if q.exists():
    data = json.loads(q.read_text(encoding='utf-8'))
    print('data.json entries', len(data))
    coords = sum(1 for r in data if r.get('lat') is not None and r.get('lon') is not None)
    print('data.json coords', coords)
