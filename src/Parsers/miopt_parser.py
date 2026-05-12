# TODO Отладить цвета

from abc import ABC
from base_parser import BaseParser
import csv
import re
import variables
import base_item


class MiOptParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['NFC']
    SKIP_EMOJIS = []

    def line_validation(self, line) -> bool:
        if '₽' in line:
            return True

        if any(char.isdigit() for char in line):
            return True

        return False

    def line_cleaner(self, line) -> str:
        """Очистка строки от мусора"""
        result = line
        for pattern in self.SKIP_PATTERNS:
            result = result.replace(pattern, '')
        return result

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)

        # Выделение цены и модели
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

    def parse(self) -> list[list[str | int]]:
        self.parsed_data = []
        for item in self.raw_data:
            if self.line_validation(item):

                if '₽' not in item:
                    model_part = item
                elif '₽' in item and model_part:
                    item = f'{model_part} {item}'
                    model_part = None

                if not model_part:
                    # Очищаем позицию от ненужных смайлов
                    clean_item = self.line_cleaner(item)

                    # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                    self.parsed_data.append([item])
                    # ==========================
                    print(f"Обрабатываем: {clean_item}")

                    # Разбиваем позицию на модель, память, цвет, регион и цену и записываем её
                    for model, memory, color, region, price in self.line_parser(clean_item):
                        manufacturer, model = self.standardize_model_name(model, memory)
                        self.parsed_data.append(self.csv_list_crafter(manufacturer, model, memory, color, region, price))
                    # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                    self.parsed_data.append([])
                    # ==========================
        return self.parsed_data


raw_data_path = '../Raw_Data/MiOpt.txt'
parser = MiOptParser(raw_data_path)

parser.execute()
