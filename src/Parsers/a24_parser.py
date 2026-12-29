import re
from abc import ABC
from base_parser import BaseParser
import variables


class A24Parser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['без блока', 'От 10шт', 'От 10 шт', 'SLIM']

    # Константы для удаления из строки
    EXCLUDED_LINES = []

    SILVER_MODELS = ['HONOR 400 5G']

    CHANGE_COLOR = {'HONOR 400 5G': {'grey': 'silver'},
                    'SAMSUNG A08': {'blue': 'DarkBlue'}}

    def line_validation(self, line) -> bool:

        if '₽' not in line:
            return False

        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        return True

    def line_cleaner(self, line) -> str:
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)

        return result

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Выделяет цену из строки и возвращает очищенную строку и цену.

        Args:
            line: Строка вида "🇦🇪SAMSUNG A17 6/128 BLACK 12400₽"

        Returns:
            Кортеж (очищенная_строка, цена)
        """
        # Находим позицию символа ₽
        ruble_pos = line.find('₽')

        if ruble_pos == -1:
            # Если символ ₽ не найден, возвращаем исходную строку и 0
            return line, 0

        # Ищем начало цены (цифры слева от ₽)
        start = ruble_pos - 1
        while start >= 0 and line[start].isdigit():
            start -= 1
        start += 1  # Возвращаемся к первой цифре

        # Извлекаем цену (без символа ₽)
        price_str = line[start:ruble_pos]

        # Преобразуем в число
        price = int(price_str) if price_str.isdigit() else 0

        # Очищаем строку: удаляем цену и символ ₽
        cleaned_line = line[:start].strip() + line[ruble_pos + 1:]

        return cleaned_line, price


raw_data_path = '../Raw_Data/A24.txt'
parser = A24Parser(raw_data_path)

parser.execute()
