from abc import ABC
from base_parser import BaseParser
import variables


class A24Parser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = []

    # Константы для удаления из строки
    EXCLUDED_LINES = []

    def line_validation(self, line) -> bool:

        if '₽' not in line:
            return False

        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        return True

    def line_cleaner(self, line) -> str:
        return line

    def remove_price(self, line: str) -> tuple[str, int]:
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

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)

        model_part, price_part = line.rsplit(' ', 1)
        price_int = int(price_part.replace('₽', ''))
        model = ' '.join(model_part.split()).strip()
        model, memory = self.extract_memory(model)

        if flags:
            for flag in flags:
                if not memory:
                    memory = None
                yield [model, memory, color, flag, price_int]
        else:
            yield [model, memory, color, flags, price_int]


raw_data_path = '../Raw_Data/A24.txt'
parser = A24Parser(raw_data_path)

parser.execute()
