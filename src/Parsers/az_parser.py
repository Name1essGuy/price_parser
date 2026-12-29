from abc import ABC
from base_parser import BaseParser
import re
import variables


class AZParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['Original Adapter', 'Original Cable']

    # Константы для удаления из строки
    EXCLUDED_EMOJIS = []
    EXCLUDED_PATTERNS = []

    CHANGE_COLOR = {'X9D': {'beige': 'gold'},

                    }

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Извлекает цену из строки с товаром.
        """
        # Ищем цену: число (с возможными пробелами внутри) и знак ₽
        # Паттерн находит число в конце строки перед ₽ или сразу перед ₽
        price_pattern = r'(\d{1,3}(?:\s\d{3})*)\s*₽'

        # Ищем все совпадения
        matches = list(re.finditer(price_pattern, line))

        if not matches:
            raise ValueError(f"Не удалось найти цену в строке: {line}")

        # Берем последнее совпадение (цена обычно в конце)
        price_match = matches[-1]

        # Извлекаем цену
        price_str = price_match.group(1)
        price = int(price_str.replace(' ', ''))

        # Получаем строку до найденной цены
        before_price = line[:price_match.start()]

        # Удаляем разделители перед ценой:
        # 1. " - " или " -" или "- "
        # 2. Просто дефис в конце (например, WHITE-)
        # 3. Если цена слиплась с названием (GREY12500), то ничего не удаляем

        # Проверяем, есть ли дефис перед ценой
        before_price_clean = re.sub(r'\s*[-–]\s*$', '', before_price)

        # Если после удаления дефиса строка не изменилась, значит цена была слитной
        # (например, GREY12500 -> GREY, удаляем только цифры)
        if before_price_clean == before_price:
            # Удаляем цифры в конце названия (если они слиплись)
            before_price_clean = re.sub(r'\d+$', '', before_price)

        # Собираем итоговую строку
        line_without_price = before_price_clean.strip()

        # Удаляем лишние пробелы и дефисы
        line_without_price = re.sub(r'\s+', ' ', line_without_price)
        line_without_price = line_without_price.rstrip('-–').strip()

        return (line_without_price, price)

    def line_validation(self, line) -> bool:
        """Валидация строки"""
        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        if '₽' not in line:
            return False

        return True

    def line_cleaner(self, line) -> str:
        """Очистка строки от мусора"""
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)

        for emoji in self.EXCLUDED_EMOJIS:
            result = result.replace(emoji, '')

        for pattern in self.EXCLUDED_PATTERNS:
            result = result.replace(pattern, '')
        return result


raw_data_path = '../Raw_Data/az.txt'
parser = AZParser(raw_data_path)

parser.execute()
