from flask import Flask, jsonify
import cloudscraper
from bs4 import BeautifulSoup

app = Flask(__name__)

ONZA_TROY_EN_GRAMOS = 31.1034768


def extraer_precio_oro(soup):
    """Intenta encontrar la celda del precio del oro con varios métodos."""

    # Método 1: a partir del link de Gold
    link = soup.find('a', href='/commodity/gold')
    if link:
        fila = link.find_parent('tr')
        if fila:
            celda = fila.find('td', id='p') or fila.find('td', class_='datatable-item')
            if celda:
                return celda.text.strip()

    # Método 2: por el atributo data-symbol (el original)
    fila = soup.find('tr', {'data-symbol': 'XAUUSD:CUR'})
    if fila:
        celda = fila.find('td', id='p') or fila.find('td', class_='datatable-item')
        if celda:
            return celda.text.strip()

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
        precio_raw = extraer_precio_oro(soup)

        if not precio_raw:
            return respuesta({
                "error": "No se encontró el precio en la fuente",
                "html_length": len(res.text),
                "title": soup.title.text.strip() if soup.title else None
            }, 404)

        precio_onza = float(precio_raw.replace(',', ''))
        precio_gramo = round(precio_onza / ONZA_TROY_EN_GRAMOS, 2)

        return respuesta({
            "material": "Oro (Gramos)",
            "precio": f"{precio_gramo} USD",
            "precio_onza_ref": f"{precio_onza} USD",
            "status": "success"
        })

    except ValueError:
        return respuesta({"error": "El valor encontrado no es un número válido"}, 500)
    except Exception as e:
        return respuesta({"error": str(e)}, 500)
