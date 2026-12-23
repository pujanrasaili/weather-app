import hashlib
import math
from datetime import datetime

import requests

from weather_cache import TTLCache


BASE_URL = "https://api.openweathermap.org/data/2.5"
REQUEST_TIMEOUT = (3.05, 10)


_weather_cache = TTLCache(ttl_seconds=600, max_entries=128)


def clear_weather_cache():
    _weather_cache.clear()


def _cache_key(endpoint, city, api_key):
    key_digest = hashlib.sha256(
        api_key.encode("utf-8")
    ).digest()

    return endpoint, city.strip().casefold(), key_digest



class WeatherServiceError(Exception):
    def __init__(self, message, status_code=502):
        super().__init__(message)
        self.status_code = status_code


def _check_status(status):
    if status == 404:
        raise WeatherServiceError("City not found.", 404)

    if status in (401, 403):
        raise WeatherServiceError(
            "Weather service authentication failed.", 503
        )

    if status == 429:
        raise WeatherServiceError(
            "Weather service request limit reached. Try again later.", 503
        )

    if status != 200:
        raise WeatherServiceError(
            "Weather service is temporarily unavailable.", 502
        )


def _fetch_json(endpoint, city, api_key, **extra_params):
    params = {
        "q": city,
        "appid": api_key,
        "units": "metric",
        **extra_params,
    }

    try:
        response = requests.get(
            f"{BASE_URL}/{endpoint}",
            params=params,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
        )
    except requests.Timeout:
        raise WeatherServiceError(
            "Weather service timed out. Please try again.", 504
        ) from None
    except requests.RequestException:
        raise WeatherServiceError(
            "Unable to connect to the weather service.", 502
        ) from None

    _check_status(response.status_code)

    try:
        data = response.json()
    except ValueError:
        raise WeatherServiceError(
            "Weather service returned invalid data.", 502
        ) from None

    if not isinstance(data, dict):
        raise WeatherServiceError(
            "Weather service returned invalid data.", 502
        )

    code = data.get("cod")

    if code is not None:
        try:
            code = int(code)
        except (TypeError, ValueError, OverflowError):
            raise WeatherServiceError(
                "Weather service returned an invalid status.", 502
            ) from None

        _check_status(code)

    return data


def _is_number(value):
    if type(value) not in (int, float):
        return False

    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _is_text(value):
    return isinstance(value, str) and bool(value.strip())


def _as_dict(value):
    return value if isinstance(value, dict) else {}


def _optional_number(value, minimum=None, maximum=None):
    if not _is_number(value):
        return None

    if minimum is not None and value < minimum:
        return None

    if maximum is not None and value > maximum:
        return None

    return value


def _normalize_current(data):
    main = _as_dict(data.get("main"))
    wind = _as_dict(data.get("wind"))
    system = _as_dict(data.get("sys"))
    conditions = data.get("weather")

    name = data.get("name")
    temperature = main.get("temp")

    if not isinstance(conditions, list) or not conditions:
        raise WeatherServiceError(
            "Weather service returned incomplete weather data.", 502
        )

    description = _as_dict(conditions[0]).get("description")

    if not (
        _is_text(name)
        and _is_number(temperature)
        and _is_text(description)
    ):
        raise WeatherServiceError(
            "Weather service returned incomplete or invalid weather data.",
            502,
        )

    country = system.get("country")

    return {
        "name": name,
        "sys": {
            "country": country if _is_text(country) else None,
        },
        "weather": [{"description": description}],
        "main": {
            "temp": temperature,
            "feels_like": _optional_number(main.get("feels_like")),
            "temp_min": _optional_number(main.get("temp_min")),
            "temp_max": _optional_number(main.get("temp_max")),
            "humidity": _optional_number(
                main.get("humidity"), minimum=0, maximum=100
            ),
        },
        "wind": {
            "speed": _optional_number(
                wind.get("speed"), minimum=0
            ),
        },
        "visibility": _optional_number(
            data.get("visibility"), minimum=0
        ),
    }


def get_weather(city, api_key):
    return _weather_cache.get_or_load(
        _cache_key("weather", city, api_key),
        lambda: _normalize_current(
            _fetch_json("weather", city, api_key)
        ),
    )


def _load_forecast(city, api_key):
    data = _fetch_json("forecast", city, api_key, cnt=5)

    try:
        entries = data["list"]

        if not isinstance(entries, list) or not entries:
            raise ValueError

        for entry in entries[:5]:
            datetime.strptime(
                entry["dt_txt"], "%Y-%m-%d %H:%M:%S"
            )

            if not _is_number(entry["main"]["temp"]):
                raise ValueError

            if not _is_text(entry["weather"][0]["main"]):
                raise ValueError

    except (KeyError, TypeError, IndexError, ValueError):
        raise WeatherServiceError(
            "Weather service returned invalid forecast data.", 502
        ) from None

    return entries[:5]



def get_forecast(city, api_key):
    return _weather_cache.get_or_load(
        _cache_key("forecast", city, api_key),
        lambda: _load_forecast(city, api_key),
    )
