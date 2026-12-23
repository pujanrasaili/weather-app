import math
from datetime import datetime

import requests


BASE_URL = "https://api.openweathermap.org/data/2.5"
REQUEST_TIMEOUT = (3.05, 10)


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


def _validate_current(data):
    try:
        numbers = (
            data["main"]["temp"],
            data["main"]["feels_like"],
            data["main"]["humidity"],
            data["main"]["temp_min"],
            data["main"]["temp_max"],
            data["wind"]["speed"],
            data["visibility"],
        )

        labels = (
            data["name"],
            data["sys"]["country"],
            data["weather"][0]["description"],
        )

        if not all(_is_number(value) for value in numbers):
            raise ValueError

        if not all(_is_text(value) for value in labels):
            raise ValueError

        if not 0 <= data["main"]["humidity"] <= 100:
            raise ValueError

        if data["wind"]["speed"] < 0 or data["visibility"] < 0:
            raise ValueError

    except (KeyError, TypeError, IndexError, ValueError):
        raise WeatherServiceError(
            "Weather service returned incomplete or invalid weather data.",
            502,
        ) from None


def get_weather(city, api_key):
    data = _fetch_json("weather", city, api_key)
    _validate_current(data)
    return data


def get_forecast(city, api_key):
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
