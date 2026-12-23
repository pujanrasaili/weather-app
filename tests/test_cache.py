import unittest
from unittest.mock import Mock, patch

from weather_cache import TTLCache
from weather_service import (
    get_weather,
    clear_weather_cache,
    WeatherServiceError,
)


class CacheTests(unittest.TestCase):

    def test_cache_hit(self):
        cache = TTLCache()
        loader = Mock(return_value={"temp": 20})

        cache.get_or_load("kathmandu", loader)
        result = cache.get_or_load("kathmandu", loader)

        self.assertEqual(result, {"temp": 20})
        self.assertEqual(loader.call_count, 1)

    def test_expiration(self):
        now = [0]
        cache = TTLCache(ttl_seconds=10, clock=lambda: now[0])
        loader = Mock(side_effect=[20, 21])

        self.assertEqual(cache.get_or_load("city", loader), 20)

        now[0] = 10

        self.assertEqual(cache.get_or_load("city", loader), 21)
        self.assertEqual(loader.call_count, 2)

    def test_least_recently_used_eviction(self):
        cache = TTLCache(max_entries=2)

        cache.get_or_load("a", lambda: 1)
        cache.get_or_load("b", lambda: 2)
        cache.get_or_load("a", lambda: 10)
        cache.get_or_load("c", lambda: 3)

        self.assertEqual(len(cache), 2)
        self.assertEqual(cache.get_or_load("a", lambda: 11), 1)
        self.assertEqual(cache.get_or_load("b", lambda: 22), 22)

    def test_failed_requests_not_cached(self):
        cache = TTLCache()
        loader = Mock(side_effect=[RuntimeError("failure"), 42])

        with self.assertRaises(RuntimeError):
            cache.get_or_load("city", loader)

        self.assertEqual(len(cache), 0)
        self.assertEqual(cache.get_or_load("city", loader), 42)

    def test_cached_data_isolation(self):
        cache = TTLCache()

        result = cache.get_or_load("city", lambda: {"temp": 20})
        result["temp"] = 99

        self.assertEqual(
            cache.get_or_load("city", lambda: None)["temp"], 20
        )

    def test_clear_cache(self):
        cache = TTLCache()
        cache.get_or_load("city", lambda: 20)
        cache.clear()

        self.assertEqual(len(cache), 0)


class WeatherCacheIntegrationTests(unittest.TestCase):

    def setUp(self):
        clear_weather_cache()
        self.addCleanup(clear_weather_cache)

    @patch("weather_service.requests.get")
    def test_repeated_city_search_uses_cache(self, mocked):
        mocked.return_value.status_code = 200
        mocked.return_value.json.return_value = {
            "cod": 200,
            "name": "Kathmandu",
            "main": {"temp": 20},
            "weather": [{"description": "clear sky"}],
        }

        get_weather("Kathmandu", "test-key")
        get_weather("kathmandu", "test-key")

        self.assertEqual(mocked.call_count, 1)

    @patch("weather_service.requests.get")
    def test_different_api_keys_are_isolated(self, mocked):
        mocked.return_value.status_code = 200
        mocked.return_value.json.return_value = {
            "cod": 200,
            "name": "Kathmandu",
            "main": {"temp": 20},
            "weather": [{"description": "clear sky"}],
        }

        get_weather("Kathmandu", "key-one")
        get_weather("Kathmandu", "key-two")

        self.assertEqual(mocked.call_count, 2)


if __name__ == "__main__":
    unittest.main()
