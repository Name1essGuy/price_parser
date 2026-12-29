from abc import ABC
from base_parser import BaseParser
import re
import variables


class RustamParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['Проблема с экраном', 'Уценка', 'Power Adapter', 'AirPods 4 Active Noise Cancellation',
                     '◾', 'Dyson', 'СРО', 'ASIS', 'MacBook', 'Google', 'Ray-Ban', 'USB-C to USB-C 1m',
                     'USB-C Cable', 'Canon', 'Marshall', 'Beats', 'PS5', 'Mouse 3', 'Проблема', 'Мятая коробка',
                     'Блок 20W', 'царапины', 'Ноутбук', 'Nintendo']

    # Константы для удаления из строки
    EXCLUDED_EMOJIS = ['▫', '️']
    EXCLUDED_PATTERNS = ['Al Black', 'Al Pur Fog', 'Al Light Blush', ' SB ', 'S/M']

    CHANGE_COLOR = {'Z Flip7': {'JetBlack': 'black'},
                    'Z Fold7': {'JetBlack': 'black'},
                    'Watch S11': {'JetBlack': 'black'},
                    's25 fe': {'JetBlack': 'black'}
                    }

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Извлекает цену из строки с товаром.
        Цена: число с возможными пробелами внутри (например, 38 500) и опциональным ₽
        """
        # Ищем цену как число с пробелами внутри (например, 38 500) или без
        # Паттерн ищет цифры, между которыми могут быть пробелы
        price_pattern = r'(\d{1,3}(?:\s\d{3})*(?:\.\d+)?)\s?₽?'

        # Находим все потенциальные цены в строке
        matches = re.findall(price_pattern, line)
        if not matches:
            raise ValueError(f"Не удалось найти цену в строке: {line}")

        # Берём последнее найденное число (цена обычно в конце)
        price_str = matches[-1]
        # Удаляем пробелы из числа
        price = int(price_str.replace(' ', ''))

        # Удаляем цену из строки
        line_without_price = re.sub(rf'{re.escape(price_str)}\s?₽?\s*', '', line).strip()
        # Убираем лишние пробелы и тире
        line_without_price = re.sub(r'\s+', ' ', line_without_price)
        line_without_price = line_without_price.rstrip('-–').strip()

        return (line_without_price, price)

    def line_validation(self, line) -> bool:
        """Валидация строки"""
        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        if '–' not in line and '—' not in line:
            return False

        # Отсеиваем eSim строки, которые не '17 Air'
        if ('eSIM'.lower() in line.lower()) and \
                ('17 Air'.lower().replace(' ', '') not in line.lower().replace(' ', '')):
            return False

        if '2sim' in line.lower().replace(' ', '') and '16pro' not in line.lower().replace(' ', ''):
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


raw_data_path = '../Raw_Data/Рустам.txt'
parser = RustamParser(raw_data_path)

parser.execute()
