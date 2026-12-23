import os

from flask import Flask, render_template, request
import requests

app = Flask(__name__)

BASE_URL = "https://api.openweathermap.org/data/2.5"
REQUEST_TIMEOUT = (3.05, 10)


def get_api_key():
    return os.environ.get("OPENWEATHER_API_KEY", "").strip()


def get_weather(city):
    response = requests.get(
        f"{BASE_URL}/weather",
        params={
            "q": city,
            "appid": get_api_key(),
            "units": "metric",
        },
        timeout=REQUEST_TIMEOUT,
    )
    return response.json()


def get_forecast(city):
    response = requests.get(
        f"{BASE_URL}/forecast",
        params={
            "q": city,
            "appid": get_api_key(),
            "units": "metric",
            "cnt": 5,
        },
        timeout=REQUEST_TIMEOUT,
    )
    return response.json()


@app.route("/", methods=["GET", "POST"])
def index():
    weather = None
    forecast = None
    error = None
    city = None

    if request.method == "POST":
        city = request.form.get("city", "").strip()

        if not get_api_key():
            return render_template(
                "index.html",
                weather=None,
                forecast=None,
                error="Weather service is not configured.",
                city=city,
            ), 503

        try:
            weather = get_weather(city)

            if weather.get("cod") != 200:
                error = f"City '{city}' not found!"
                weather = None
            else:
                forecast_data = get_forecast(city)
                forecast = forecast_data.get("list", [])

        except (requests.RequestException, ValueError):
            weather = None
            forecast = None
            error = "Weather data is temporarily unavailable."

    return render_template(
        "index.html",
        weather=weather,
        forecast=forecast,
        error=error,
        city=city,
    )


if __name__ == "__main__":
    app.run(debug=False)
