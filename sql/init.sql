CREATE TABLE IF NOT EXISTS raw_weather_data (
	id SERIAL PRIMARY KEY,
	location VARCHAR(100),
	date DATE,
	raw_data JSONB,
	extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
	UNIQUE(location, date)
);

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


CREATE INDEX IF NOT EXISTS idx_raw_location_date ON raw_weather_data(location, date);
CREATE INDEX IF NOT EXISTS idx_cleaned_location_date ON cleaned_weather_data(location, date);
CREATE INDEX IF NOT EXISTS idx_cleaned_date ON cleaned_weather_data(date);

COMMENT ON TABLE raw_weather_data IS 'Тут хранятся сырые данные с сервиса Visual Crossing Weather';
COMMENT ON TABLE cleaned_weather_data IS 'Тут хранятся очищенные и преобразованные погодные данные';