from http.server import BaseHTTPRequestHandler
import cloudscraper
from bs4 import BeautifulSoup
import json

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


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            scraper = cloudscraper.create_scraper(
                browser={
                    'browser': 'chrome',
                    'platform': 'windows',
                    'desktop': True
                }
            )

            url = "https://tradingeconomics.com/commodities"
            res = scraper.get(url, timeout=10)

            if res.status_code == 200:
                soup = BeautifulSoup(res.text, 'html.parser')
                precio_raw = extraer_precio_oro(soup)

                if precio_raw:
                    precio_onza = float(precio_raw.replace(',', ''))
                    precio_gramo = round(precio_onza / ONZA_TROY_EN_GRAMOS, 2)

                    payload = {
                        "material": "Oro (Gramos)",
                        "precio": f"{precio_gramo} USD",
                        "precio_onza_ref": f"{precio_onza} USD",
                        "status": "success"
                    }
                    status_code = 200
                else:
                    # Debug: muestra qué recibió realmente el servidor
                    payload = {
                        "error": "No se encontró el precio en la fuente",
                        "html_length": len(res.text),
                        "title": soup.title.text.strip() if soup.title else None
                    }
                    status_code = 404
            else:
                payload = {"error": f"Error del sitio origen: {res.status_code}"}
                status_code = res.status_code

        except ValueError:
            payload = {"error": "El valor encontrado no es un
