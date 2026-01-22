import requests
import pandas as pd
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv('VISUAL_CROSSING_API_KEY')
BASE_URL = "https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline"

def test_simple_query():
	location = "Moscow"
	start_date = "2024-01-01"
	end_date = "2024-01-03"
	url = f"{BASE_URL}/{location}/{start_date}/{end_date}"
	params = {
		'key': API_KEY,
		'unitGroup': 'metric',
		'include': 'days',
		'contentType': 'json'
	}
	response = requests.get(url, params = params)
	if response.status_code == 200:
		data = response.json()
		print(f"Успешно! Получены данные для {data['address']}")
		print(f"Количество дней: {len(data['days'])}")

		import json
		with open('sample_data.json', 'w') as f:
			json.dump(data, f, indent = 2)
		print("Данные сохранены в sample_data.json")
		
		if data['days']:
			print("\nСтруктура данных первого дня:")
			print(json.dumps(data['days'][0], indent = 2)[:500] + "...")
	else:
		print(f"Ошибка c кодом: {response.status_code}")
		print(response.text)
if __name__ == "__main__":
	test_simple_query()