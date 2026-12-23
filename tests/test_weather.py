import os
import unittest
from weather_service import clear_weather_cache
from unittest.mock import Mock, patch

import requests

from app import app
from weather_service import (
    WeatherServiceError,
    get_weather,
    get_forecast,
)


WEATHER = {
    "cod": 200,
    "name": "Kathmandu",
    "sys": {"country": "NP"},
    "weather": [{"description": "clear sky"}],
    "main": {
        "temp": 20,
        "feels_like": 19,
        "humidity": 50,
        "temp_min": 18,
        "temp_max": 22,
    },
    "wind": {"speed": 2},
    "visibility": 10000,
}

FORECAST = {
    "cod": "200",
    "list": [{
        "dt_txt": "2026-12-23 12:00:00",
        "main": {"temp": 21},
        "weather": [{"main": "Clear"}],
    }],
}


def mock_response(status=200, data=None):
    response = Mock()
    response.status_code = status
    response.json.return_value = data
    return response


class WeatherServiceTests(unittest.TestCase):

    def setUp(self):
        clear_weather_cache()
        self.addCleanup(clear_weather_cache)
        clear_weather_cache()
        self.addCleanup(clear_weather_cache)

    @patch("weather_service.requests.get")
    def test_weather_success(self, mocked):
        mocked.return_value = mock_response(data=WEATHER)
        self.assertEqual(
            get_weather("Kathmandu", "test-key")["name"],
            "Kathmandu",
        )

        self.assertTrue(
            mocked.call_args.args[0].startswith("https://")
        )
        self.assertEqual(
            mocked.call_args.kwargs["timeout"], (3.05, 10)
        )
        self.assertFalse(
            mocked.call_args.kwargs["allow_redirects"]
        )

    @patch("weather_service.requests.get")
    def test_forecast_success(self, mocked):
        mocked.return_value = mock_response(data=FORECAST)
        result = get_forecast("Kathmandu", "test-key")
        self.assertEqual(len(result), 1)
        self.assertEqual(
            mocked.call_args.kwargs["params"]["cnt"], 5
        )

    @patch("weather_service.requests.get")
    def test_http_error_statuses(self, mocked):
        cases = [(404, 404), (401, 503), (403, 503),
                 (429, 503), (500, 502), (302, 502)]

        for provider_status, expected in cases:
            with self.subTest(provider_status=provider_status):
                mocked.return_value = mock_response(
                    status=provider_status
                )

                with self.assertRaises(WeatherServiceError) as ctx:
                    get_weather("Kathmandu", "test-key")

                self.assertEqual(ctx.exception.status_code, expected)

    @patch("weather_service.requests.get")
    def test_timeout(self, mocked):
        mocked.side_effect = requests.Timeout("private details")

        with self.assertRaises(WeatherServiceError) as ctx:
            get_weather("Kathmandu", "test-key")

        self.assertEqual(ctx.exception.status_code, 504)
        self.assertNotIn("private details", str(ctx.exception))

    @patch("weather_service.requests.get")
    def test_connection_failure(self, mocked):
        mocked.side_effect = requests.ConnectionError()

        with self.assertRaises(WeatherServiceError) as ctx:
            get_weather("Kathmandu", "test-key")

        self.assertEqual(ctx.exception.status_code, 502)

    @patch("weather_service.requests.get")
    def test_invalid_json(self, mocked):
        mocked.return_value = mock_response()
        mocked.return_value.json.side_effect = ValueError()

        with self.assertRaises(WeatherServiceError):
            get_weather("Kathmandu", "test-key")

    @patch("weather_service.requests.get")
    def test_incomplete_weather(self, mocked):
        mocked.return_value = mock_response(data={"cod": 200})

        with self.assertRaises(WeatherServiceError):
            get_weather("Kathmandu", "test-key")

    @patch("weather_service.requests.get")
    def test_invalid_forecast(self, mocked):
        mocked.return_value = mock_response(
            data={"cod": "200", "list": [{}]}
        )

        with self.assertRaises(WeatherServiceError):
            get_forecast("Kathmandu", "test-key")


class WeatherAppTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_homepage(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_empty_city(self):
        response = self.client.post("/", data={"city": " "})
        self.assertEqual(response.status_code, 400)

    def test_long_city(self):
        response = self.client.post("/", data={"city": "A" * 101})
        self.assertEqual(response.status_code, 400)

    def test_missing_api_key(self):
        with patch.dict(os.environ, {"OPENWEATHER_API_KEY": ""}):
            with patch("app.get_weather") as mocked:
                response = self.client.post(
                    "/", data={"city": "Kathmandu"}
                )

                self.assertEqual(response.status_code, 503)
                mocked.assert_not_called()

    def test_current_weather_success(self):
        with patch.dict(os.environ, {"OPENWEATHER_API_KEY": "test-key"}):
            with patch("app.get_weather", return_value=WEATHER):
                with patch(
                    "app.get_forecast", return_value=FORECAST["list"]
                ):
                    response = self.client.post(
                        "/", data={"city": "Kathmandu"}
                    )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Kathmandu", response.data)

    def test_forecast_failure_preserves_current_weather(self):
        with patch.dict(os.environ, {"OPENWEATHER_API_KEY": "test-key"}):
            with patch("app.get_weather", return_value=WEATHER):
                with patch(
                    "app.get_forecast",
                    side_effect=WeatherServiceError("Forecast failed"),
                ):
                    response = self.client.post(
                        "/", data={"city": "Kathmandu"}
                    )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Kathmandu", response.data)
        self.assertIn(b"Forecast unavailable", response.data)


if __name__ == "__main__":
    unittest.main()
