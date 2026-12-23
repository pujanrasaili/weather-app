import os
import unicodedata

from flask import Flask, render_template, request

from weather_service import (
    WeatherServiceError,
    get_weather,
    get_forecast,
)


app = Flask(__name__)


def get_api_key():
    return os.environ.get("OPENWEATHER_API_KEY", "").strip()


def render_weather(city=None, weather=None, forecast=None,
                   error=None, status=200):
    return render_template(
        "index.html",
        city=city,
        weather=weather,
        forecast=forecast,
        error=error,
    ), status


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_weather()

    city = request.form.get("city", "").strip()

    if not city:
        return render_weather(
            error="Please enter a city name.",
            status=400,
        )

    if len(city) > 100:
        return render_weather(
            error="City name must not exceed 100 characters.",
            status=400,
        )

    if any(unicodedata.category(char) == "Cc" for char in city):
        return render_weather(
            error="City name contains invalid characters.",
            status=400,
        )

    api_key = get_api_key()

    if not api_key:
        return render_weather(
            city=city,
            error="Weather service is not configured.",
            status=503,
        )

    try:
        weather = get_weather(city, api_key)
    except WeatherServiceError as error:
        return render_weather(
            city=city,
            error=str(error),
            status=error.status_code,
        )

    try:
        forecast = get_forecast(city, api_key)
    except WeatherServiceError:
        return render_weather(
            city=city,
            weather=weather,
            error="Forecast unavailable. Current weather is shown below.",
        )

    return render_weather(
        city=city,
        weather=weather,
        forecast=forecast,
    )


if __name__ == "__main__":
    app.run(debug=False)
