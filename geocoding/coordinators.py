import requests
from django.conf import settings
from .models import Place


def fetch_coordinates(apikey, address):
    base_url = "https://geocode-maps.yandex.ru/1.x"
    try:
        response = requests.get(base_url, timeout=5 ,params={
            "geocode": address,
            "apikey": apikey,
            "format": "json",
        })
        response.raise_for_status()
        found_places = response.json()['response']['GeoObjectCollection']['featureMember']
    except requests.exceptions.RequestException:
        return None

    if not found_places:
        return None

    most_relevant = found_places[0]
    lon, lat = most_relevant['GeoObject']['Point']['pos'].split(" ")
    return lat, lon


def get_coordinates(address, coordinates):
    if address not in coordinates:
        coordinates[address] = fetch_coordinates(
            settings.GEO_APIKEY_YANDEX, address
        )
        if coordinates[address]:
            latitude, longitude = coordinates[address]
            Place.objects.create(
                latitude=latitude, longitude=longitude, address=address)
    return coordinates[address]
