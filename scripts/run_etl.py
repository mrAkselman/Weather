import sys
import os
import logging
from datetime import datetime, timedelta

# Добавляем путь к нашему пакету
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from weather_etl.extract import WeatherExtractor
from weather_etl.transform import transform_multiple_locations
from weather_etl.load import WeatherDatabase

def main():
    """Запуск полного ETL пайплайна."""
    
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 60)
    print("🚀 ЗАПУСК ПОЛНОГО ETL ПАЙПЛАЙНА")
    print("=" * 60)
    
    try:
        # 1. НАСТРОЙКИ
        locations = ["Moscow", "London"]  # Начнем с двух городов
        days_back = 3  # Возьмем 3 дня для теста
        
        print(f"\n📍 Локации: {', '.join(locations)}")
        print(f"📅 Данные за последние {days_back} дней")
        
        # 2. ПОДКЛЮЧЕНИЕ К БАЗЕ ДАННЫХ
        print("\n1. 🔧 ПОДКЛЮЧЕНИЕ К БАЗЕ ДАННЫХ...")
        db = WeatherDatabase()
        db.create_tables()  # Создаст таблицы если их нет
        print("   ✅ База данных готова")
        
        # 3. EXTRACT - ИЗВЛЕЧЕНИЕ ДАННЫХ
        print("\n2. 📥 EXTRACT - ИЗВЛЕЧЕНИЕ ДАННЫХ ИЗ API...")
        extractor = WeatherExtractor()
        all_raw_data = []
        
        for location in locations:
            print(f"   📍 Получение данных для {location}...")
            try:
                # Получаем данные за последние N дней
                data = extractor.get_last_n_days(location, days=days_back)
                
                if data.get('days'):
                    all_raw_data.append(data)
                    print(f"   ✅ Получено {len(data['days'])} дней")
                    
                    # Сохраняем сырые данные
                    for day in data['days']:
                        db.save_raw_data(location, day['datetime'], data)
                else:
                    print(f"   ⚠️ Нет данных для {location}")
                    
            except Exception as e:
                print(f"   ❌ Ошибка для {location}: {e}")
                continue
        
        if not all_raw_data:
            print("   ❌ Не получены данные ни для одной локации")
            return
        
        # 4. TRANSFORM - ПРЕОБРАЗОВАНИЕ ДАННЫХ
        print("\n3. 🔄 TRANSFORM - ПРЕОБРАЗОВАНИЕ ДАННЫХ...")
        transformed_df = transform_multiple_locations(all_raw_data)
        
        if transformed_df.empty:
            print("   ❌ Нет данных после преобразования")
            return
        
        print(f"   ✅ Преобразовано {len(transformed_df)} записей")
        print(f"   📊 Колонки: {', '.join(transformed_df.columns.tolist())}")
        
        # Сохраняем промежуточный результат
        os.makedirs('data', exist_ok=True)
        transformed_df.to_csv('data/transformed_weather.csv', index=False)
        print("   💾 Промежуточные данные сохранены в data/transformed_weather.csv")
        
        # 5. LOAD - ЗАГРУЗКА В БАЗУ ДАННЫХ
        print("\n4. 📤 LOAD - ЗАГРУЗКА В БАЗУ ДАННЫХ...")
        db.save_cleaned_data(transformed_df)
        print("   ✅ Данные загружены в базу")
        
        # 6. ПРОВЕРКА РЕЗУЛЬТАТОВ
        print("\n5. ✅ ПРОВЕРКА РЕЗУЛЬТАТОВ...")
        
        # Проверяем сколько записей в базе для каждой локации
        for location in locations:
            try:
                last_date = db.get_last_date_for_location(location)
                if last_date:
                    print(f"   📍 {location}: данные до {last_date}")
                else:
                    print(f"   📍 {location}: нет данных в базе")
            except:
                print(f"   📍 {location}: ошибка при проверке")
        
        # Получаем сводку
        print("\n6. 📈 ФИНАЛЬНАЯ СВОДКА...")
        summary = db.get_data_for_report(days_back=days_back)
        
        if not summary.empty:
            print(f"   📊 Всего записей в отчете: {len(summary)}")
            print("\n   Пример данных из базы:")
            print(summary.head().to_string(index=False))
            
            # Сохраняем отчет
            summary.to_csv('data/weather_report.csv', index=False)
            print("\n   💾 Отчет сохранен в data/weather_report.csv")
        
        print("\n" + "=" * 60)
        print("🎉 ETL ПАЙПЛАЙН УСПЕШНО ВЫПОЛНЕН!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    
    if success:
        print("\n🎯 СЛЕДУЮЩИЕ ШАГИ:")
        print("1. Проверьте файлы в папке 'data/'")
        print("2. Проверьте данные в PostgreSQL:")
        print("   psql -h 172.17.80.1 -U generala -d Weather")
        print("   SELECT COUNT(*) FROM cleaned_weather_data;")
        print("   SELECT * FROM cleaned_weather_data LIMIT 3;")
    else:
        print("\n⚠️  НЕОБХОДИМО ПРОВЕРИТЬ:")
        print("1. Подключение к PostgreSQL")
        print("2. Работу API ключа")
        print("3. Доступ к интернету")