from datetime import datetime, timezone


def validate_city(city: str) -> str:
    cleaned = city.strip()
    if not cleaned:
        raise ValueError("Please enter a city name.")
    if len(cleaned) < 2:
        raise ValueError("Please enter at least 2 characters.")
    return cleaned


def format_temperature(value: float, unit: str) -> str:
    if unit == "imperial":
        converted = (value * 9 / 5) + 32
        return f"{converted:.1f}°F"
    return f"{value:.1f}°C"


def format_timestamp(timestamp: int, timezone_offset: int = 0) -> str:
    try:
        dt = datetime.fromtimestamp(timestamp + timezone_offset, tz=timezone.utc)
    except (ValueError, OSError, OverflowError):
        return "Unknown"
    return dt.strftime("%H:%M")


def get_weather_icon(condition: str) -> str:
    condition = condition.lower()
    icons = {
        "clear": "☀️",
        "clouds": "☁️",
        "rain": "🌧️",
        "drizzle": "🌦️",
        "snow": "❄️",
        "mist": "🌫️",
        "thunderstorm": "⛈️",
        "fog": "🌁",
    }
    return icons.get(condition, "🌤️")


def get_background_color(condition: str) -> str:
    condition = condition.lower()
    colors = {
        "clear": "#fff7cc",
        "clouds": "#dfe6ef",
        "rain": "#b8c7d9",
        "drizzle": "#c6d9ea",
        "snow": "#eef7ff",
        "mist": "#e6e6e6",
        "thunderstorm": "#6d7b8f",
        "fog": "#d7d7d7",
    }
    return colors.get(condition, "#f7f9fc")
