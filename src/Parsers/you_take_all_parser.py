# TODO Сделать создание словаря для YouTakeAll
#  Склеивать строки перед добавлением в словарь?

from abc import ABC
from base_parser import BaseParser
import variables
import re


class YouTakeAllParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['Roborock', 'Dreame', 'Vivo', 'Vacuum', 'Power Adapter', 'Intel Core', 'мятая коробка']

    # Константы для удаления из строки
    EXCLUDED_EMOJIS = ['•']
    EXCLUDED_SUBSTRINGS = ['От 1 шт - ', 'SM-L705F']

    def line_validation(self, line) -> bool:
        if line == '':
            return False
        if '•' not in line and 'От 1 шт' not in line:
            return False
        if 'slim' in line.lower() \
                and not any(item in line.lower() for item in ['spark slim', 'note 14 pro']):
            return False
        return True

    def line_cleaner(self, line) -> str:
        clean_line = line
        if '•' in line:
            for region in self.EMOJI_TO_COUNTRY.keys():
                clean_line = clean_line.replace(region, '').strip()
            for emoji in self.EXCLUDED_EMOJIS:
                clean_line = clean_line.replace(emoji, '').strip()
            for substring in self.EXCLUDED_SUBSTRINGS:
                clean_line = clean_line.replace(substring, '').strip()
        else:
            for substring in self.EXCLUDED_SUBSTRINGS:
                clean_line = clean_line.replace(substring, '').strip()
            clean_line = clean_line.replace(' ', '')
        return clean_line

    def line_parser(self, line):
        pass

    def remove_price(self, line: str) -> tuple[str, int]:
        """
        Извлекает цену из строки с ценой (например, '-3000' или '3000').
        Возвращает (строка_без_цены, цена)
        """
        # Удаляем возможный дефис или пробелы
        line = line.strip()

        # Ищем число в конце строки
        match = re.search(r'(\d[\d\s]*\d|\d)$', line)
        if not match:
            raise ValueError(f"Не удалось найти цену в строке: {line}")
        price_str = match.group(1).replace(' ', '')
        price = int(price_str)

        # Удаляем цену из строки
        line_without_price = line[:match.start()].strip()
        return line_without_price, price

    def parse(self) -> list[list[str | int]]:
        self.parsed_data = []
        new_positions_json_data = {}
        skip_flag = False
        raw_model_line = None  # исходная строка модели (с •)
        current_region = None  # регион из модели
        current_color = None
        current_memory = None
        current_model = None

        for item in self.raw_data:
            if not self.line_validation(item):
                continue

            if '•' in item:
                # --- Строка с моделью ---
                if any(pattern in item for pattern in self.SKIP_PATTERNS):
                    skip_flag = True
                else:
                    skip_flag = False

                if not skip_flag:
                    # Сохраняем исходную строку как ключ (без изменений)
                    raw_model_line = item.strip()

                    # Извлекаем регион из этой же строки (до очистки)
                    temp_line, regions = self.determine_regions(item, self.EMOJI_TO_COUNTRY)
                    current_region = regions[0] if regions else ''

                    # Очищаем от мусора и извлекаем цвет, модель, память
                    clean_line = self.line_cleaner(item)
                    redacted_model, color = self.determine_color(clean_line, variables.COLORS)
                    model, memory = self.extract_memory(redacted_model)
                    current_color = color
                    current_memory = memory
                    current_model = model

            elif not skip_flag and raw_model_line is not None:
                # --- Строка с ценой ---
                # Проверяем, что это действительно строка с ценой (содержит цифры и "От 1 шт")
                if not any(c.isdigit() for c in item) or 'От 1 шт' not in item:
                    continue

                price_line, price = self.remove_price(item)

                # Если регион не найден в модели, пробуем извлечь из строки с ценой (как fallback)
                if not current_region:
                    temp_line, regions = self.determine_regions(item, self.EMOJI_TO_COUNTRY)
                    current_region = regions[0] if regions else ''

                # Стандартизируем производителя и модель
                manufacturer, standardized_model = self.standardize_model_name(current_model, current_memory)

                # Формируем стандартизированное имя (без цены)
                standardized_name = self.csv_list_crafter(
                    manufacturer,
                    standardized_model,
                    current_memory,
                    current_color,
                    current_region,
                    price
                )[0]

                # --- Сохранение в JSON с накоплением для одного ключа ---
                key = raw_model_line  # используем исходную строку модели как ключ

                if key not in new_positions_json_data:
                    new_positions_json_data[key] = standardized_name
                else:
                    existing = new_positions_json_data[key]
                    if isinstance(existing, list):
                        if standardized_name not in existing:
                            existing.append(standardized_name)
                    else:
                        if existing != standardized_name:
                            new_positions_json_data[key] = [existing, standardized_name]

                # --- Добавление в CSV (всегда добавляем) ---
                self.parsed_data.append([standardized_name, price])

        if new_positions_json_data:
            self.create_approved_dict(new_positions_json_data)

        return self.parsed_data


raw_data_path = '../Raw_Data/YouTakeAll.txt'
parser = YouTakeAllParser(raw_data_path)

parser.execute()
