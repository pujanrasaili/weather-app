from flask import Flask, render_template, request
import requests

app = Flask(__name__)

API_KEY = 'REVOKED_API_KEY'
BASE_URL = 'http://api.openweathermap.org/data/2.5'

def get_weather(city):
    url = f'{BASE_URL}/weather?q={city}&appid={API_KEY}&units=metric'
    res = requests.get(url)
    return res.json()

def get_forecast(city):
    url = f'{BASE_URL}/forecast?q={city}&appid={API_KEY}&units=metric&cnt=5'
    res = requests.get(url)
    return res.json()

@app.route('/', methods=['GET', 'POST'])
def index():
    weather = None
    forecast = None
    error = None
    city = None

    if request.method == 'POST':
        city = request.form['city']
        weather = get_weather(city)
        if weather.get('cod') != 200:
            error = f"City '{city}' not found!"
            weather = None
        else:
            forecast_data = get_forecast(city)
            forecast = forecast_data.get('list', [])

    return render_template('index.html', weather=weather, forecast=forecast, error=error, city=city)

if __name__ == '__main__':
    app.run(debug=True)