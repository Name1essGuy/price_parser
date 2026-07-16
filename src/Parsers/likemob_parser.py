from abc import ABC
from base_parser import BaseParser
import re
import variables


class LikeMobParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['SM-', 'штук', 'AirPods Pro 2 USB-C  R', 'AirPods Pro 2 USB-C  L', 'AirPods Pro 2 USB-C Box',
                     'ОТ 5 ШТУК']

    CHANGE_COLOR = {'X7d 8': {'grey': 'silver'},
                    'Мини 3 Про': {'blue': 'Синий',
                                   'black': 'Чёрный'},
                    'Миди': {'black': 'Чёрный'},
                    'Fold 7': {'JetBlack': 'black'},
                    'Flip 7': {'JetBlack': 'black'}
                    }

    def line_validation(self, line) -> bool:
        if '-' not in line:
            return False
        if any(skip_pattern in line for skip_pattern in self.SKIP_PATTERNS):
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
            line: Строка вида "🇷🇺Note 15  6/128 Purple-11800"

        Returns:
            Кортеж (очищенная_строка, цена)
        """
        # Находим позицию последнего дефиса (разделитель перед ценой)
        dash_pos = line.rfind('-')

        if dash_pos == -1:
            # Если дефис не найден, возвращаем исходную строку и 0
            return line, 0

        # Извлекаем цену после дефиса
        price_str = line[dash_pos + 1:].strip()

        # Преобразуем в число
        price = int(price_str) if price_str.isdigit() else 0

        # Очищаем строку: удаляем дефис и цену
        cleaned_line = line[:dash_pos].strip()

        return cleaned_line, price


raw_data_path = '../Raw_Data/LikeMob.txt'
parser = LikeMobParser(raw_data_path)

parser.execute()
