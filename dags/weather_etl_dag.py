from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
import sys
import os

default_args = {
	'owner': 'weather_team',
	'depends_on_past': False,
	'start_date': datetime(2024, 1, 1),
	'email_on_failure': False,
	'email_on_retry': False,
	'retries': 2,
	'retry_delay': timedelta(minutes = 5),
}

def run_etl_pipeline():
	import sys
	import os
	import logging

	from airflow.models import Variable
	locations_str = Variable.get("weather_locations", default_var="Moscow,London,Berlin")
	locations = [loc.strip() for loc in locations_str.split(',')]
	days_back = 1
	sys.path.append('/opt/airflow')
	try:
		from weather_etl.extract import WeatherExtractor
		from weather_etl.transform import transform_multiple_locations
		from weather_etl.load import WeatherDatabase

		logging.basicConfig(level = logging.INFO)
		logger = logging.getLogger(__name__)
		logger.info("Запуск etl пайплайна из AirFlow")

		db = WeatherDatabase()
		extractor = WeatherExtractor()
		all_data = []

		for location in locations:
			try:
				logger.info(f"Извлечение данных для {location}")
				data = extractor.get_last_n_days(location, days = days_back)
				if data.get('days'):
					all_data.append(data)
					for day in data['days']:
						db.save_raw_data(location, day['datetime'], data)
			except Exception as e:
				logger.error(f"Ошибка для локации {location}: {e}")
				continue
		if not all_data:
			logger.warning("Нет данных для оработки")
			return
		transformed_df = transform_multiple_locations(all_data)
		if transformed_df.empty:
			logger.warning("Нет данных после преобразования")
			return
		logger.info(f"Преобразовано {len(transformed_df)} записей")

		db.save_cleaned_data(transformed_df)
		logger.info(f"Загружено {len(transformed_df)} записей в базу")
		report = db.get_data_for_report(days_back = 7)
		if not report.empty:
			logger.info(f"Создан отчет из {len(report)} аписей")
		logger.info("ETL пайплайн успешно выполнен")
	except Exception as e:
		logger.error(f"Ошибка в ETL пайпланйе: {e}")
		raise

dag = DAG(
	'weather_etl_daily',
	default_args = default_args,
	description = "Ежедневный ETL пайплайн для загрузки погодных данных",
	schedule_interval = '0 2 * * *',
	catchup = False,
	tags = ['weather', 'etl'],
)

run_etl_task = PythonOperator(
	task_id = 'run_etl_pipeline',
	python_callable = run_etl_pipeline,
	dag = dag,
)

test_connection_task = BashOperator(
	task_id = 'test_database_connection',
	bash_command = 'echo "Тест соединения..." && sleep 2',
	dag = dag,
)

test_connection_task >> run_etl_task