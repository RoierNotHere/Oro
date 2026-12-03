import re
from flask import Flask, jsonify
import cloudscraper
from bs4 import BeautifulSoup

app = Flask(__name__)

ONZA_TROY_EN_GRAMOS = 31.1034768


def a_numero(texto):
    """Convierte '3,748.76' en float. Devuelve None si no es número."""
    try:
        return float(texto.strip().replace(',', ''))
    except ValueError:
        return None


def extraer_precio_oro(soup):
    """Busca la fila de Gold en la tabla y devuelve el primer número que encuentre."""
    links = soup.find_all('a', href=re.compile(r'^(https?://[^/]+)?/commodity/gold/?$'))

    for link in links:
        fila = link.find_parent('tr')
        if not fila:
            continue  # es un link del menú, no de la tabla

        # Primero intenta con id="p"
        celda = fila.find('td', id='p')
        if celda:
            valor = a_numero(celda.get_text())
            if valor is not None:
                return valor

        # Si no, toma la primera celda con un número
        for td in fila.find_all('td'):
            valor = a_numero(td.get_text())
            if valor is not None:
                return valor

    return None


def respuesta(payload, status_code=200):
    r = jsonify(payload)
    r.status_code = status_code
    r.headers['Access-Control-Allow-Origin'] = '*'
    return r


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def precio_oro(path):
    try:
        scraper = cloudscraper.create_scraper(
            browser={'browser': 'chrome', 'platform': 'windows', 'desktop': True}
        )

        res = scraper.get("https://tradingeconomics.com/commodities", timeout=10)

        if res.status_code != 200:
            return respuesta({"error": f"Error del sitio origen: {res.status_code}"}, res.status_code)

        soup = BeautifulSoup(res.text, 'html.parser')
        precio_onza = extraer_precio_oro(soup)

        if precio_onza is None:
            # Debug para ver qué está recibiendo realmente el servidor
            idx = res.text.find('/commodity/gold')
            return respuesta({
                "error": "No se encontró el precio en la fuente",
                "title": soup.title.text.strip() if soup.title else None,
                "links_gold": len(soup.find_all('a', href=re.compile(r'/commodity/gold'))),
                "filas_tr": len(soup.find_all('tr')),
                "snippet": res.text[idx - 200: idx + 600] if idx != -1 else "No aparece '/commodity/gold' en el HTML"
            }, 404)

        precio_gramo = round(precio_onza / ONZA_TROY_EN_GRAMOS, 2)

        return respuesta({
            "material": "Oro (Gramos)",
            "precio": f"{precio_gramo} USD",
            "precio_onza_ref": f"{precio_onza} USD",
            "status": "success"
        })

    except Exception as e:
        return respuesta({"error": str(e)}, 500)
