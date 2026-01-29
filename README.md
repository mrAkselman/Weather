# Weather ETL Pipeline
# Клонируйте проект
git clone https://github.com/mrAkselman/Weather.git
cd Weather

# Скопируйте шаблон, добавьте API ключ и внесите данные для подключения к БД
cp .env.example .env

# Запустите все сервисы и подождите около 30 секунд, для запуска всех сервисов
docker-compose up -d

# Установите Python библиотеки, на всякий случай 
docker-compose exec airflow-webserver pip install pandas python-dotenv sqlalchemy psycopg2-binary

# Откройте Airflow, порт 8082
Сайт: http://localhost:8082

# Запустите пайплайн, включите DAG, наблюдайте, все должно работать
Найдите DAG weather_etl_daily