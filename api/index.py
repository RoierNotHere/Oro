from flask import Flask, jsonify
import cloudscraper
from bs4 import BeautifulSoup

app = Flask(__name__)

ONZA_TROY_EN_GRAMOS = 31.1034768
URL = "https://tradingeconomics.com/commodity/gold"


def a_numero(texto):
    """Convierte '3,751.24' en float. Devuelve None si no es número."""
    try:
        return float(texto.strip().replace(',', ''))
    except (ValueError, AttributeError):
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

        res = scraper.get(URL, timeout=10)

        if res.status_code != 200:
            return respuesta({"error": f"Error del sitio origen: {res.status_code}"}, res.status_code)

        soup = BeautifulSoup(res.text, 'html.parser')
        span = soup.find('span', id='market_last')
        precio_onza = a_numero(span.get_text()) if span else None

        if precio_onza is None:
            idx = res.text.find('market_last')
            return respuesta({
                "error": "No se encontró el precio en la fuente",
                "title": soup.title.text.strip() if soup.title else None,
                "html_length": len(res.text),
                "snippet": res.text[max(idx - 200, 0): idx + 400] if idx != -1 else "No aparece 'market_last' en el HTML"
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
