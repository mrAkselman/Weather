import requests
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import time

logger = logging.getLogger(__name__)

class WeatherExtractor:
	def __init__(self, api_key: str = None):
		self.api_key = api_key
		self.base_url = "https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline"

		if not self.api_key:
			import os
			from dotenv import load_dotenv
			load_dotenv()
			self.api_key = os.getenv('VISUAL_CROSSING_API_KEY')
		if not self.api_key:
			logger.error("API ключ не найден")
			raise ValueError("API не найден, ошибка")

	def get_historical_data(
		self,
		location: str,
		start_date: str,
		end_date: Optional[str] = None,
		include:str = 'days'
	) -> Dict:
		try:
			if end_date:
				url = f"{self.base_url}/{location}/{start_date}/{end_date}"
			else:
				url = f"{self.base_url}/{location}/{start_date}"
			params = {
				'key': self.api_key,
				'unitGroup': 'metric',
				'include': include,
				'contentType': 'json'
			}

			logger.info(f"Запрос данных для локации: {location} в период с {start_date} по {end_date or start_date}")

			response = requests.get(url, params = params, timeout = 30)
			response.raise_for_status()

			data = response.json()

			logger.info(f"Получено данных для локации {location} для количества дней: {len(data.get('days', []))}")
			return data
		except Exception as e:
			logger.error(f"Какая то неожиданная ошибка, смотри: {e}")
			raise
	def get_multiple_locations(
		self,
		locations: List[str],
		start_date: str,
		end_date: Optional[str] = None,
		delay: float = 1.0
	) -> List[Dict]:
		all_data = []

		for location in locations:
			try:
				logger.info(f"Получение данных для локации: {location}")
				data = self.get_historical_data(location, start_date, end_date)
				all_data.append(data)
				if delay > 0 and location != locations[-1]:
					time.sleep(delay)
			except Exception as e:
				logger.warning(f"Почему то не удалось получить данные для локации {location}: {e}")
				continue
		logger.info(f"Успешно получены данные для: {len(all_data)} из {len(locations)} локаций")
		return all_data
	def get_last_n_days(self, location: str, days: int = 7) -> Dict:
		end_date = datetime.now().strftime('%Y-%m-%d')
		start_date = (datetime.now() - timedelta(days = days - 1)).strftime('%Y-%m-%d')

		return self.get_historical_data(location, start_date, end_date)
	
def extract_weather_data(location: str, start_date: str, end_date: str = None) -> Dict:
	extractor = WeatherExtractor()
	return extractor.get_historical_data(location, start_date, end_date)

if __name__ == "__main__":
	import json
	logging.basicConfig(level = logging.INFO)
	try:
		extractor = WeatherExtractor()
		data = extractor.get_historical_data("Moscow", "2026-01-07", "2026-01-08")

		with open('data/moscow_weather.json', 'w') as f:
			json.dump(data, f, indent = 2)
			print("Тест норм")
	except Exception as e:
		print(f"Ошибка: {e}")