import  logging
from typing import Optional, List, Dict
from datetime import datetime, date
import pandas as pd
from sqlalchemy import create_engine, text, Table, Column, MetaData, inspect
from sqlalchemy.types import Integer, String, Float, Date, DateTime, JSON
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

class WeatherDatabase:
	def __init__(self, connection_string: Optional[str] = None):
		import os
		from dotenv import load_dotenv
		load_dotenv()

		db_config = {
			'host': os.getenv('DB_HOST', '172.17.80.1'),
			'port': os.getenv('DB_PORT', 5432),
			'database': os.getenv('DB_NAME', 'Weather'),
			'user': os.getenv('DB_USER', 'generala'),
			'password': os.getenv('DB_PASSWORD', '')
		}

		self.connection_string = (
                f"postgresql://{db_config['user']}:{db_config['password']}"
                f"@{db_config['host']}:{db_config['port']}/{db_config['database']}"
        )

		self.engine = create_engine(self.connection_string)
		self.test_connection()

	def test_connection(self):
		try:
			with self.engine.connect() as conn:
				conn.execute(text("SELECT 1"))
			logger.info("Подключение к БД успешно установлено")
		except Exception as e:
			logger.error(f"Ошибка подключения к БД: {e}")
			raise
	
	def create_tables(self):
		try:
			with self.engine.connect() as conn:
				conn.execute(text("""
						CREATE TABLE IF NOT EXISTS raw_weather_data (
                        id SERIAL PRIMARY KEY,
                        location VARCHAR(100),
                        date DATE,
                        raw_data JSONB,
                        extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(location, date)
                    );
                """))
				conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS cleaned_weather_data (
                        id SERIAL PRIMARY KEY,
                        location VARCHAR(100),
                        date DATE,
                        temp_max DECIMAL(5,2),
                        temp_min DECIMAL(5,2),
                        temp_avg DECIMAL(5,2),
                        feels_like DECIMAL(5,2),
                        humidity DECIMAL(5,2),
                        precipitation DECIMAL(5,2),
                        snow DECIMAL(5,2),
                        wind_speed DECIMAL(5,2),
                        wind_dir DECIMAL(5,2),
                        cloud_cover DECIMAL(5,2),
                        conditions VARCHAR(100),
                        description TEXT,
                        sunrise TIME,
                        sunset TIME,
                        moon_phase DECIMAL(5,2),
                        uv_index INTEGER,
                        temp_range DECIMAL(5,2),
                        precipitation_category VARCHAR(20),
                        temp_category VARCHAR(20),
                        day_of_week VARCHAR(10),
                        week_number INTEGER,
                        loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(location, date)
                    );
                """))
				conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_raw_location_date 
                    ON raw_weather_data(location, date);
                    
                    CREATE INDEX IF NOT EXISTS idx_cleaned_location_date 
                    ON cleaned_weather_data(location, date);
                    
                    CREATE INDEX IF NOT EXISTS idx_cleaned_date 
                    ON cleaned_weather_data(date);
                """))
				conn.commit()
			logger.info("Таблицы созданы или уже существуют")
		except SQLAlchemyError as e:
			logger.error(f"Ошибка при создании таблиц: {e}")
			raise
	
	def save_raw_data(self, location: str, date_str: str, raw_data: Dict):
		try:
			query = """
			INSERT INTO raw_weather_data (location, date, raw_data)
            VALUES (:location, :date, :raw_data)
            ON CONFLICT (location, date) 
            DO UPDATE SET 
                raw_data = EXCLUDED.raw_data,
                extracted_at = CURRENT_TIMESTAMP
            """
			with self.engine.connect() as conn:
				conn.execute(
					text(query),
					{
						'location': location,
						'date': date_str,
						'raw_data': str(raw_data)
					}
				)
				conn.commit()
			logger.debug(f"Сырые данные сохранены для локации {location} на {date_str}")
		except SQLAlchemyError as e:
			logger.error(f"Ошибка при сохранении сырых данных: {e}")
			raise

	def save_cleaned_data(self, df: pd.DataFrame):
		if df.empty:
			logger.warning("Для сравнения нет данных")
			return
		try:
			df_to_save = df.copy()
			df_to_save['date'] = df_to_save['date'].dt.strftime('%Y-%m-%d')
			df_to_save.to_sql(
				'cleaned_weather_data',
				self.engine,
				if_exists = 'append',
				index = False,
				method = 'multi',
				chunksize = 1000
			)
			logger.info(f"Сохранено {len(df)} записей в cleaned_weather_data")
		except SQLAlchemyError as e:
			logger.error(f"Ошибка при сохранении данных:{e}")
		raise

	def get_last_date_for_location(self, location: str) -> Optional[date]:
		try:
			query = """
		SELECT MAX(date) as last_date 
		FROM cleaned_weather_data 
		WHERE location = :location
		"""

			with self.engine.connect() as conn:
				result = conn.execute(text(query), {'location': location})
				last_date = result.scalar()
			return last_date

		except SQLAlchemyError as e:
			logger.error(f"Ошибка при получении последней даты: {e}")
			return None

	def get_data_for_report(self, days_back: int = 30):
		try:
			query = """
            SELECT 
                location,
                date,
                temp_avg,
                temp_max,
                temp_min,
                precipitation,
                humidity,
                wind_speed,
                conditions,
                temp_category
            FROM cleaned_weather_data
            WHERE date >= CURRENT_DATE - INTERVAL '%s days'
            ORDER BY location, date DESC
            """
			df = pd.read_sql_query(query, self.engine, params=(days_back,))
			logger.info(f"Получено {len(df)} записей для отчета")
			return df
		
		except Exception as e:
			logger.error(f"Ошибка при получении данных для отчета: {e}")
			return pd.DataFrame()
    
	def table_exists(self, table_name: str) -> bool:
		return inspect(self.engine).has_table(table_name)

	def load_weather_data(df: pd.DataFrame, connection_string: Optional[str] = None):
		db = WeatherDatabase(connection_string)
		db.save_cleaned_data(df)