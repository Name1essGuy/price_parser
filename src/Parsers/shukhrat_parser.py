# TODO Отладить цвета

from abc import ABC
from base_parser import BaseParser
import csv
import re
import variables
import base_item


class ShukhratParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = []
    SKIP_EMOJIS = ['☄', '🔥', '📱']

    def line_validation(self, line) -> bool:
        if not any(char.isdigit() for char in line):
            return False

        if any(emoji in line for emoji in self.SKIP_EMOJIS):
            return False
        return True

    def line_cleaner(self, line) -> str:
        """Очистка строки от мусора"""
        result = line
        return result

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)

        print(f'                     {line}')
        # Выделение цены и модели
        match = re.search(r'(\d+)$', line)  # Ищет цифры в конце строки
        if match:
            price_int = int(match.group(1))

        model = line.replace(str(price_int), '').strip()
        model, memory = self.extract_memory(model)

        if flags:
            for flag in flags:
                if not memory:
                    memory = None
                yield [model, memory, color, flag, price_int]
        else:
            yield [model, memory, color, flags, price_int]


raw_data_path = '../Raw_Data/Шухрат.txt'
parser = ShukhratParser(raw_data_path)

parser.execute()
