import requests

from config import API_BASE_URL, API_KEY, DEFAULT_UNITS, LANGUAGE


class WeatherAPIError(Exception):
    """Base class for weather API related errors."""


class CityNotFoundError(WeatherAPIError):
    """Raised when the provided city cannot be found."""


class NetworkError(WeatherAPIError):
    """Raised when the request fails due to network issues."""


class WeatherService:
    def __init__(self, api_key: str | None = None, units: str = DEFAULT_UNITS):
        self.api_key = api_key or API_KEY
        self.units = units

    def get_current_weather(self, city: str) -> dict:
        if not self.api_key or self.api_key == "YOUR_OPENWEATHER_API_KEY":
            raise WeatherAPIError("Set a valid OpenWeatherMap API key in config.py.")

        params = {
            "q": city,
            "appid": self.api_key,
            "units": self.units,
            "lang": LANGUAGE,
        }

        try:
            response = requests.get(API_BASE_URL, params=params, timeout=10)
            response.raise_for_status()
        except requests.exceptions.Timeout as exc:
            raise NetworkError("The request timed out. Please try again.") from exc
        except requests.exceptions.ConnectionError as exc:
            raise NetworkError("Internet connection issue. Please check your connection.") from exc
        except requests.exceptions.HTTPError as exc:
            if response.status_code == 404:
                raise CityNotFoundError("The city was not found. Please try another name.") from exc
            raise WeatherAPIError(f"Weather API error: {response.status_code}") from exc
        except requests.exceptions.RequestException as exc:
            raise NetworkError("Unable to fetch weather data right now.") from exc

        try:
            payload = response.json()
        except ValueError as exc:
            raise WeatherAPIError("The weather service returned an invalid response.") from exc

        if payload.get("cod") != 200:
            raise CityNotFoundError(payload.get("message", "The city could not be found."))

        return payload
