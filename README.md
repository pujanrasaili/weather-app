# Weather App

A Flask-based web application for searching current weather conditions
and short-term forecasts using the OpenWeather API.

## Features

- Weather search by city name
- Current temperature and feels-like temperature
- Humidity, wind speed and visibility
- Minimum and maximum temperatures
- Five forecast entries at three-hour intervals
- Input validation and user-friendly error messages
- Automatic handling of missing optional weather data
- In-memory caching to reduce unnecessary API requests

## Technology Stack

- Python 3.13
- Flask
- Requests
- HTML, CSS and JavaScript
- OpenWeather API
- Python unittest
- GitHub Actions

## Project Structure

```text
weather-app/
|-- app.py
|-- weather_service.py
|-- weather_cache.py
|-- requirements.txt
|-- templates/
|   `-- index.html
|-- static/
|   |-- css/
|   |-- js/
|   `-- images/
|-- tests/
|-- .github/workflows/
`-- README.md
```

## Architecture

| Component | Responsibility |
| --- | --- |
| app.py | Flask routes, input validation and rendering |
| weather_service.py | API requests, response validation and error handling |
| weather_cache.py | Expiring, bounded in-memory cache |
| templates | HTML presentation |
| static | Styling, browser behaviour and attribution assets |
| tests | Automated regression tests |

## Installation

Python 3.13 is recommended.

Clone the repository:

```powershell
git clone https://github.com/pujanrasaili/weather-app.git
cd weather-app
```

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## API Configuration

Create an API key through [OpenWeather](https://openweathermap.org/).

Configure the key in the current PowerShell session:

```powershell
$secureKey = Read-Host "Enter OpenWeather API key" -AsSecureString

$env:OPENWEATHER_API_KEY = (
    New-Object System.Management.Automation.PSCredential(
        "weather", $secureKey
    )
).GetNetworkCredential().Password
```

Never commit API keys or other credentials to source control.

## Running the Application

```powershell
& .\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 in your browser.

## Running Tests

```powershell
& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

The automated test suite covers:

- Successful weather and forecast requests
- Invalid and empty search inputs
- Missing API configuration
- HTTP errors and network failures
- Request timeouts
- Malformed API responses
- Missing optional weather fields
- Cache hits, expiration and eviction
- Cache isolation and unsuccessful requests

Automated tests mock external API requests and do not require
a real OpenWeather API key.

Core workflows have also been manually verified against the live API.

## Reliability and Security

- API credentials are provided through environment variables.
- External API requests use HTTPS and explicit timeouts.
- Unexpected API responses are handled gracefully.
- Flask debug mode is disabled by default.
- Successful weather responses are cached for ten minutes.
- Cache storage is limited to 128 entries.

## Continuous Integration

GitHub Actions runs dependency checks and automated tests on
Windows and Ubuntu using Python 3.13.

## Known Limitations

- Weather accuracy and availability depend on OpenWeather.
- Forecast timestamps are displayed in UTC.
- The forecast displays five time intervals, not five days.
- Cached weather data may be up to ten minutes old.
- The in-memory cache is local to each application process.
- The Flask development server is intended for local development,
  not production deployment.

## Data Attribution

Weather data provided by [OpenWeather](https://openweathermap.org/).

The OpenWeather logo is supplied by OpenWeather and is used
for provider attribution.

## Author

Pujan Rasaili

BSc (Hons) Software Engineering, University of Bedfordshire.
