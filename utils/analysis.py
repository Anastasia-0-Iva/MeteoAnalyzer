from meteostat import Point, Daily, Stations
from datetime import datetime
import pandas as pd
from typing import Any, Optional

class MeteoAnalyzer(): #Координаты для Питера: lon = 30.315816, lat = 59.938985
    def __init__(self):
        self.lon: Optional[float] = None
        self.lat: Optional[float] = None
        self.start_data: Optional[datetime] = None
        self.end_data: Optional[datetime] = None
        self.weather_df: Optional[pd.DataFrame] = None

    #Задаём координаты
    def coordinates(self, lon: float, lat: float) -> None:
        if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
            raise TypeError('Широта или долгота указаны неверно')
        self.lon = lon #Ширина
        self.lat = lat #Долгота

    #Задаём временной диапазон
    def range_data(self, start_data: datetime, end_data: datetime) -> None:
        if not isinstance(start_data, datetime) or not isinstance(end_data, datetime):
            raise TypeError('Временной диапазон указан неверно')
        self.start_data = start_data #Дата "От"
        self.end_data = end_data #Дата "До"

    #Получаем DataFrame
    def import_data(self) -> Any:
        if not hasattr(self, 'lon') or not hasattr(self, 'lat'):
            raise ValueError('Координаты не заданы')
        if not hasattr(self, 'start_data') or not hasattr(self, 'end_data'):
            raise ValueError('Временной диапазон не задан')
        location = Point(self.lon, self.lat)
        data = Daily(location, self.start_data, self.end_data)
        df = data.fetch()

        if df.empty:
            print(
                f"Внимание: Данные за период с {self.start_data.date()} по {self.end_data.date()} для координат ({self.lat}, {self.lon}) не найдены.")
            self.weather_df = pd.DataFrame()  # Сохраняем пустой DataFrame
        else:
            print(f"Успешно загружены погодные данные за период с {self.start_data.date()} по {self.end_data.date()}.")
            self.weather_df = df  # Сохраняем DataFrame как атрибут класса

        return self.weather_df

    #Получаем информацию об осадках
    def get_precipitation(self) -> Optional[pd.DataFrame]:
        if self.weather_df is None or self.weather_df.empty:
            print("Ошибка: Данные не были импортированы или пусты.")
            return None

        required_cols = ['prcp', 'snow', 'tavg'] #Кол-во осадков, снег, температура
        if not all(col in self.weather_df.columns for col in required_cols):
            missing = [col for col in required_cols if col not in self.weather_df.columns]
            print(f"Ошибка: В DataFrame отсутствуют необходимые столбцы: {missing}")
            return None

        df_precipitation = self.weather_df[['prcp', 'snow', 'tavg']].copy()
        df_precipitation['data'] = df_precipitation.index.date

        return df_precipitation

    #Фильтруем осадки (снег)
    def get_snow_days(self) -> Optional[pd.DataFrame]:
        df_raw = self.get_precipitation()
        if df_raw is None:
            return None

        snow_days = df_raw[df_raw['snow'] > 0].copy()
        return snow_days

    #Фильтруем осадки (дождь)
    def get_rain_days(self) -> Optional[pd.DataFrame]:
        df_raw = self.get_precipitation()
        if df_raw is None:
            return None

        rain_days = df_raw[(df_raw['prcp'] > 0) & (df_raw['snow'] == 0)].copy()
        return rain_days

    #Другие осадки (мокрый снег/град)
    def get_mix(self) -> Optional[pd.DataFrame]:
        df_raw = self.get_precipitation()
        if df_raw is None:
            return None

        mix_days = df_raw[(df_raw['prcp'] > 0) | (df_raw['snow'] > 0)].copy()
        return mix_days

    #Без осадков
    def no_precipitation(self) -> Optional[pd.DataFrame]:
        df_raw = self.get_precipitation()
        if df_raw is None:
            return None

        dry_days = df_raw[(df_raw['prcp'] == 0) & (df_raw['snow'] == 0)].copy()
        return dry_days

    def get_total_days(self) -> Optional[int]:
        if self.weather_df is None or self.weather_df.empty:
            return None
        return len(self.weather_df)

    #Получаем кол-во дней с разными осадками и без осадков
    def count_weather_days(self) -> dict[str, int]:
        results_count = {}
        snow_df = self.get_snow_days()
        rain_df = self.get_rain_days()
        mix_df = self.get_mix()
        dry_df = self.no_precipitation()

        results_count['snow'] = len(snow_df) if snow_df is not None else 0
        results_count['rain'] = len(rain_df) if rain_df is not None else 0
        results_count['mix'] = len(mix_df) if mix_df is not None else 0
        results_count['dry'] = len(dry_df) if dry_df is not None else 0

        total_days_with_data = self.get_total_days()
        if total_days_with_data is not None:
            results_count['total_days_with_data'] = total_days_with_data
        else:
            total_days_with_data = (results_count['snow'] + results_count['rain'] + results_count['mix'] + results_count['dry'])

        return results_count

    #Вычисление процентного соотношения погодных условий
    def percentage_ratio(self) -> dict[str, float]:
        if not hasattr(self, 'results_count') or self.results_count is None or \
                not hasattr(self, 'total_days_with_data') or self.total_days_with_data is None:
            self.count_weather_days()

        if not hasattr(self, 'total_days_with_data') or self.total_days_with_data == 0:
            print("Ошибка: Нет данных для расчёта.")
            return {}

        results_percentage = {}

        results_percentage['snow'] = (self.results_count['snow'] / self.total_days_with_data) * 100 if self.total_days_with_data != 0 else 0
        results_percentage['rain'] = (self.results_count['rain'] / self.total_days_with_data) * 100 if self.total_days_with_data != 0 else 0
        results_percentage['mix'] = (self.results_count['mix'] / self.total_days_with_data) * 100 if self.total_days_with_data != 0 else 0
        results_percentage['dry'] = (self.results_count['dry'] / self.total_days_with_data) * 100 if self.total_days_with_data != 0 else 0

    #Оформляем вывод данных
    def get_result(self) -> None:
        if not hasattr(self, 'weather_df') or self.weather_df is None or \
                not hasattr(self, 'total_days_with_data') or self.total_days_with_data is None:
            print("Ошибка: Статистика погодных дней не была рассчитана. Сначала вызовите count_weather_days().")
            return
        weather_percentages = self.percentage_ratio()
        if not weather_percentages and self.total_days_with_data == 0:
            print("Нет данных для анализа погодных условий.")
            return
        print(f'Исторические данные за выбранный период:')

        if self.total_days_with_data > 0:
            print(f'Дождь: {self.weather_df.get("rain", 0)} дней из {self.total_days_with_data}. '
                  f'В процентном соотношении: {weather_percentages.get("rain", 0.0):.2f}%')
            print(f'Снег: {self.weather_df.get("snow", 0)} дней из {self.total_days_with_data}. '
                  f'В процентном соотношении: {weather_percentages.get("snow", 0.0):.2f}%')
            print(f'Смешанные осадки: {self.weather_df.get("mix", 0)} дней из {self.total_days_with_data}. '
                  f'В процентном соотношении: {weather_percentages.get("mix", 0.0):.2f}%')
            print(f'Дни без осадков: {self.weather_df.get("dry", 0)} дней из {self.total_days_with_data}. '
                  f'В процентном соотношении: {weather_percentages.get("dry", 0.0):.2f}%')
        else:
            print("За выбранный период данные не найдены или общее количество дней равно 0.")



if __name__ == "__main__":
    analyzer = MeteoAnalyzer()
    analyzer.coordinates(30.315816, 59.938985) #СПб
    analyzer.range_data(datetime(2024, 1, 1), datetime(2024, 12, 31))
    analyzer.import_data()
    analyzer.get_result()
