from abc import ABC
from base_parser import BaseParser
import re
import variables


class SherzodParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['OPPO', 'UMIDIGI', '🔋', 'ASUS', 'Ryzen', 'Ruzen', 'MSI', 'Processor', 'RTX-3050', 'Marshall',
                     'Intel Core', 'MagicBook X14', '₽']

    def line_validation(self, line) -> bool:
        if not any(char.isdigit() for char in line):
            return False

        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        pattern = r'ОТ \d*ШТ'
        if re.search(pattern, line):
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

        # Выделение цены и модели
        price_int = 0
        match = re.findall(r'\d+', line)
        if match:
            price_int = max(match, key=int)

        model = line.replace(str(price_int), '').strip()
        model, memory = self.extract_memory(model)

        if flags:
            for flag in flags:
                if not memory:
                    memory = None
                yield [model, memory, color, flag, price_int]
        else:
            yield [model, memory, color, flags, price_int]


raw_data_path = '../Raw_Data/Шерзод.txt'
parser = SherzodParser(raw_data_path)

parser.execute()
