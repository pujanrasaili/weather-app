import os
import unittest
from weather_service import clear_weather_cache
from unittest.mock import Mock, patch

from app import app
from weather_service import get_weather, WeatherServiceError


def response(data):
    result = Mock()
    result.status_code = 200
    result.json.return_value = data
    return result


def minimal_weather():
    return {
        "cod": 200,
        "name": "Kathmandu",
        "main": {"temp": 20},
        "weather": [{"description": "clear sky"}],
    }


class OptionalWeatherTests(unittest.TestCase):

    def setUp(self):
        clear_weather_cache()
        self.addCleanup(clear_weather_cache)

    @patch("weather_service.requests.get")
    def test_missing_optional_fields(self, mocked):
        mocked.return_value = response(minimal_weather())
        weather = get_weather("Kathmandu", "test-key")

        self.assertEqual(weather["main"]["temp"], 20)
        self.assertIsNone(weather["visibility"])
        self.assertIsNone(weather["main"]["humidity"])
        self.assertIsNone(weather["wind"]["speed"])
        self.assertIsNone(weather["sys"]["country"])

    @patch("weather_service.requests.get")
    def test_invalid_optional_fields(self, mocked):
        data = minimal_weather()
        data["main"]["humidity"] = 150
        data["wind"] = {"speed": -5}
        data["visibility"] = -10

        mocked.return_value = response(data)
        weather = get_weather("Kathmandu", "test-key")

        self.assertIsNone(weather["main"]["humidity"])
        self.assertIsNone(weather["wind"]["speed"])
        self.assertIsNone(weather["visibility"])

    @patch("weather_service.requests.get")
    def test_missing_required_temperature(self, mocked):
        data = minimal_weather()
        data["main"] = {}
        mocked.return_value = response(data)

        with self.assertRaises(WeatherServiceError):
            get_weather("Kathmandu", "test-key")

    @patch("weather_service.requests.get")
    def test_optional_weather_renders(self, mocked):
        forecast = {
            "cod": "200",
            "list": [{
                "dt_txt": "2026-12-23 12:00:00",
                "main": {"temp": 21},
                "weather": [{"main": "Clear"}],
            }],
        }

        mocked.side_effect = [
            response(minimal_weather()),
            response(forecast),
        ]

        with patch.dict(
            os.environ, {"OPENWEATHER_API_KEY": "test-key"}
        ):
            result = app.test_client().post(
                "/", data={"city": "Kathmandu"}
            )

        self.assertEqual(result.status_code, 200)
        self.assertIn(b"Kathmandu", result.data)
        self.assertIn(b"&mdash;", result.data)
        self.assertIn(b"5-Step Forecast (UTC)", result.data)
        self.assertIn(b"12-23 12:00", result.data)
        self.assertIn(b"OpenWeather", result.data)


if __name__ == "__main__":
    unittest.main()
