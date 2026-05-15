from abc import ABC
from base_parser import BaseParser
import re
import variables


class MiHonorParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['🛴', '🎮', '▫']

    # Константы для удаления из строки
    EXCLUDED_LINES = ['^']

    def line_validation(self, line) -> bool:

        if '₽' not in line:
            return False

        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        return True

    def line_cleaner(self, line) -> str:
        result = line
        result = result[:result.index('₽') + 1]
        return result

    def extract_memory(self, model: str) -> tuple[str, str | None]:
        """Извлекает память из модели и возвращает (модель_без_памяти, память)"""

        # 1. Паттерн: цифры/цифры + опционально Gb/Tb (пример: 12/256gb, 8/1Tb)
        memory_match = re.search(r'(\d+\+\d+)\s*(GB?|TB?)?\b', model, re.IGNORECASE)

        if memory_match:
            memory = memory_match.group(1)  # Берем "12/256" или "8/1"
            unit = memory_match.group(2) if memory_match.group(2) else ''

            # Нормализуем единицу измерения
            if unit and unit.upper().startswith('T'):
                memory = f"{memory}TB"
            elif unit and unit.upper().startswith('G'):
                memory = f"{memory}Gb"
            else:
                # Если единицы нет, проверяем вторую цифру
                _, second_part = memory.split('+')
                if second_part in ('1', '2'):
                    memory = f"{memory}TB"
                else:
                    memory = f"{memory}Gb"

            model_clean = model.replace(memory_match.group(0), '').strip()
            model_clean = ' '.join(model_clean.split())
            return model_clean, memory.replace('+', '/')  # Заменяем / на + для единообразия

        # 2. Паттерн: цифры + Gb или Tb (пример: 256Gb, 2Tb)
        memory_match = re.search(r'\b(\d+(?:\.\d+)?)\s*(GB?|TB?)\b', model, re.IGNORECASE)

        if memory_match:
            value = memory_match.group(1)
            unit = memory_match.group(2)

            # Нормализуем единицу измерения
            if unit.upper().startswith('T'):
                memory = f"{value}TB"
            else:
                memory = f"{value}Gb"

            model_clean = model.replace(memory_match.group(0), '').strip()
            model_clean = ' '.join(model_clean.split())
            return model_clean, memory

        # 3. Конкретные цифры: 32, 64, 128, 256, 512 (без единиц измерения)
        memory_match = re.search(r'\b(32|64|128|256|512)\b', model)

        if memory_match:
            memory = memory_match.group(1) + 'Gb'  # По умолчанию добавляем Gb
            model_clean = model.replace(memory_match.group(0), '').strip()
            model_clean = ' '.join(model_clean.split())
            return model_clean, memory

        # 4. Ничего не нашли
        return model, None

    def remove_price(self, line: str) -> tuple[str, int]:
        """
        Выделяет цену из строки и возвращает очищенную строку и цену.

        Args:
            line: Строка вида "Honor X5C 4/64GB Gray 6000₽🇷🇺"

        Returns:
            Кортеж (очищенная_строка, цена_в_копейках)
        """
        # Находим позицию последнего пробела перед ценой
        # Цена обычно идет перед валютой и флагом
        parts = line.split()

        # Ищем часть, которая содержит цифры и символ валюты
        price_str = None
        price_index = -1

        for i, part in enumerate(parts):
            # Проверяем, содержит ли часть цифры и символ ₽
            if '₽' in part and any(char.isdigit() for char in part):
                price_str = part
                price_index = i
                break

        if price_str is None:
            # Если цена не найдена, возвращаем исходную строку и 0
            return line, 0

        # Очищаем строку от цены
        cleaned_parts = parts[:price_index] + parts[price_index + 1:]
        cleaned_line = ' '.join(cleaned_parts)

        # Извлекаем числовое значение из цены (убираем ₽ и все нецифровые символы)
        price_value = ''.join(filter(str.isdigit, price_str))
        price = int(price_value) if price_value else 0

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

        if 'Mate pad se'.lower() in model.lower() and 'WI-FI'.lower() not in model.lower():
            model = f'{model} LTE'

        if flags:
            for flag in flags:
                if not memory:
                    memory = None
                yield [model, memory, color, flag, price_int]
        else:
            yield [model, memory, color, flags, price_int]


raw_data_path = '../Raw_Data/MiHonor.txt'
parser = MiHonorParser(raw_data_path)

parser.execute()
