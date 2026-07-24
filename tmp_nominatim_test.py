import requests

url = 'https://nominatim.openstreetmap.org/search'
params = {
    'q': 'Av. Arequipa 1234, Lima, Peru',
    'format': 'json',
    'limit': 1,
    'countrycodes': 'pe',
}
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 ProgresolBuscadorApp/1.0',
    'Accept': 'application/json',
    'Accept-Language': 'es',
    'From': 'admin@progresol.com',
}

try:
    r = requests.get(url, params=params, headers=headers, timeout=10)
    print('status', r.status_code)
    print('content-type', r.headers.get('content-type'))
    print(r.text[:500])
except Exception as e:
    print('error', e)
