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
    SKIP_PATTERNS = ['SM-', 'штук', 'AirPods Pro 2 USB-C  R', 'AirPods Pro 2 USB-C  L', 'AirPods Pro 2 USB-C Box']

    def line_validation(self, line) -> bool:
        if '-' not in line:
            return False
        if any(skip_pattern in line for skip_pattern in self.SKIP_PATTERNS):
            return False
        return True

    def line_cleaner(self, line) -> str:
        return line

    def remove_price(self, line: str) -> tuple[str, int]:
        """
        Выделяет цену из строки и возвращает очищенную строку и цену.

        Args:
            line: Строка вида "🇷🇺Note 15  6/128 Purple-11800"

        Returns:
            Кортеж (очищенная_строка, цена)
        """
        # Находим позицию дефиса (разделитель перед ценой)
        dash_pos = line.find('-')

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

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)

        model_part, price_part = line.rsplit('-', 1)
        price_digits = re.sub(r'\D', '', price_part)
        price_int = int(price_digits)
        model = ' '.join(model_part.split()).strip()
        model, memory = self.extract_memory(model)

        if flags:
            for flag in flags:
                if not memory:
                    memory = None
                yield [model, memory, color, flag, price_int]
        else:
            yield [model, memory, color, flags, price_int]


raw_data_path = '../Raw_Data/LikeMob.txt'
parser = LikeMobParser(raw_data_path)

parser.execute()
