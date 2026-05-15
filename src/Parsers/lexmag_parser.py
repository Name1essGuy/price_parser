from abc import ABC
from base_parser import BaseParser
import re
import variables


class LexMagParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    def line_validation(self, line) -> bool:
        if not any(char.isdigit() for char in line):
            return False

        return True

    def line_cleaner(self, line) -> str:
        """Очистка строки от мусора"""
        result = line
        return result

    def remove_price(self, line: str) -> tuple[str, int]:
        """
        Выделяет цену из строки и возвращает очищенную строку и цену.

        Args:
            line: Строка вида "S26 Ultra s948 12/512Gb Black🇰🇼86500"

        Returns:
            Кортеж (очищенная_строка, цена)
        """
        # Ищем позицию, где начинается цена (цифры в конце строки)
        # Идем с конца строки и ищем первую цифру
        price_start = -1

        for i in range(len(line) - 1, -1, -1):
            if line[i].isdigit():
                price_start = i
            elif price_start != -1:
                # Нашли конец цены (первый нецифровой символ после цифр)
                break

        if price_start == -1:
            # Если цифры не найдены, возвращаем исходную строку и 0
            return line, 0

        # Извлекаем цену
        price_str = line[price_start:]

        # Преобразуем в число
        price = int(price_str) if price_str.isdigit() else 0

        # Очищаем строку: удаляем цену
        cleaned_line = line[:price_start].strip()

        return cleaned_line, price

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)

        # Выделение цены и модели
        price_int = 0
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


raw_data_path = '../Raw_Data/Lexmag.txt'
parser = LexMagParser(raw_data_path)

parser.execute()
