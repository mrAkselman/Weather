import pandas as pd
import logging
from typing import Dict, List, Optional
from datetime import datetime 

logger = logging.getLogger(__name__)

def flatten_weather_data(api_response: Dict) -> pd.DataFrame:
	try:
		location = api_response.get('address', 'Unknown')
		days_data = api_response.get('days', [])

		if not days_data:
			logger.warning(f"Нет данных за этот день для {location}")
			return pd.DataFrame()
		records = []
		for day in days_data:
			record = {
				'location': location,
				'date': day.get('datetime'),
				'temp_max': day.get('tempmax'),
				'temp_min': day.get('tempmin'),
				'temp_avg': day.get('temp'),
				'feels_like': day.get('feelslike'),
				'humidity': day.get('humidity'),
				'precipitation': day.get('precip'),
				'snow': day.get('snow', 0),
				'wind_speed': day.get('windspeed'),
				'wind_dir': day.get('winddir'),
				'cloud_cover': day.get('cloudcover'),
				'conditions': day.get('conditions'),
				'description': day.get('description'),
				'sunrise': day.get('sunrise'),
				'sunset': day.get('sunset'),
				'moon_phase': day.get('moonphase'),
				'uv_index': day.get('uvindex')
			}
			records.append(record)
		df = pd.DataFrame(records)
		logger.info(f"Обработано {len(df)} дней для локации: {location}")
		return df
	except Exception as e:
		logger.error(f"Какая то ошибка при преобразовании данных: {e}")
		raise

def clean_weather_data(df: pd.DataFrame) -> pd.DataFrame:
	if df.empty: return df
	cleaned = df.copy()
	cleaned['date'] = pd.to_datetime(cleaned['date'])
	numeric_cols = ['temp_max', 'temp_min', 'temp_avg', 'precipitation', 'humidity', 'wind_speed', 'cloud_cover']
	for col in numeric_cols:
		if col in cleaned.columns:
			cleaned[col] = pd.to_numeric(cleaned[col], errors = 'coerce')
			cleaned[col] = cleaned.groupby('location')[col].transform(lambda x: x.fillna(x.mean())
			)
	cleaned['temp_range'] = cleaned['temp_max'] - cleaned['temp_min']
	cleaned['precipitation_category'] = pd.cut(
		cleaned['precipitation'],
		bins = [-float('inf'), 0, 0.1, 5, 20, float('inf')],
		labels = ['none', 'trace', 'light', 'moderate', 'heavy']
	)
	cleaned['temp_category'] = pd.cut(
		cleaned['temp_avg'],
		bins = [-float('inf'), -10, 0, 10, 20, 30, float('inf')],
		labels = ['extreme_cold', 'cold', 'cool', 'mild', 'warm', 'hot']
	)
	cleaned['day_of_week'] = cleaned['date'].dt.day_name()
	cleaned['week_number'] = cleaned['date'].dt.isocalendar().week

	logger.info(f"Проработано и очищено {len(cleaned)} записей")
	return cleaned

def transform_multiple_locations(data_list: List[Dict]) -> pd.DataFrame:
	all_dfs = []
	for data in data_list:
		try:
			df = flatten_weather_data(data)
			if not df.empty:
				cleaned_df = clean_weather_data(df)
				all_dfs.append(cleaned_df)
		except Exception as e:
			logger.error(f"Ошибка при обработке данных: {e}")
			continue
	if all_dfs:
		return pd.concat(all_dfs, ignore_index = True)
	else: return pd.DataFrame()

if __name__ == "__main__":
	import json
	from extract import extract_weather_data
	logging.basicConfig(level = logging.INFO)
	data = extract_weather_data("Moscow", "2026-08-01", "2026-09-01")
	df = flatten_weather_data(data)
	cleaned_df = clean_weather_data(df)
	cleaned_df.to_csv('data/moscow_weather_cleaned.csv', index = False)
	print("✅ Преобразование успешно!")
	print(f"Количество записей: {len(cleaned_df)}")
	print(f"Колонки: {list(cleaned_df.columns)}")
	print("\nПервые строки:")
	print(cleaned_df.head())