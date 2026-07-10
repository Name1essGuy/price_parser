from abc import ABC
from base_parser import BaseParser
import re
import csv
import variables
from typing import Dict


class OurPriceParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.OUR_NOMENCLATURE_REGIONS

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['Строки', 'Цена от 10шт позиция']

    def read_file(self) -> list[list[str]]:
        """Читает csv файл вместо txt"""
        self.raw_data = []
        with open(self.file_path, 'r', newline='', encoding='utf-8-sig') as file:
            reader = csv.reader(file, delimiter=';')
            for row in reader:
                self.raw_data.append(row)
        return self.raw_data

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

    def line_validation(self, line) -> bool:
        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False
        if not line or line.strip() == '':
            return False
        return True

    def line_cleaner(self, line) -> str:
        result = line
        return result

    def extract_price(self, line: str) -> tuple[str, int]:
        """В этом парсере нет цен, возвращаем строку и 0"""
        return line, 0

    def parse(self) -> Dict:
        # Переменные
        self.parsed_data = {}  # Финальные распаршенные позиции (JSON)
        new_positions_json_data = {}  # Позиции, которых нет в одобренном словаре (JSON)

        # Парс
        for index, nested in enumerate(self.raw_data):
            for item in nested:

                # Валидация строки
                if self.line_validation(item):

                    # Преобразовываем строку
                    clean_item = self.line_cleaner(item)  # Очистка от мусора
                    raw_string, item_price = self.extract_price(clean_item)  # Экстракция цены
                    raw_item_name, item_regions = self.extract_regions(raw_string,
                                                                       self.EMOJI_TO_COUNTRY)  # Экстракция регионов
                    is_approved = self.check_approved_position(raw_string)  # Проверка по одобренному словарю

                    print(raw_item_name)
                    # Совпадение с одобренной позицией
                    if is_approved:
                        for _ in is_approved['parsed_name']:
                            approved_item_name = _
                            if approved_item_name not in self.parsed_data:
                                self.parsed_data[approved_item_name] = {"content": {}}

                            content = self.parsed_data[approved_item_name]["content"]

                            if item_regions:
                                for region in item_regions:
                                    if region not in content or item_price < content[region]:
                                        content[region] = item_price
                            else:
                                if item_regions not in content or item_price < content[item_regions]:
                                    content[item_regions] = item_price

                    # Позиция не найдена в одобренных
                    else:
                        # Разбивка позиции на оставшиеся части
                        for model, memory, color, region, price in self.line_parser(raw_item_name, item_regions,
                                                                                    item_price):
                            manufacturer, model = self.standardize_model_name(model, memory)
                            parsed_item_name, parsed_item_region, parsed_item_price = self.data_crafter(manufacturer,
                                                                                                        model, memory,
                                                                                                        color, region,
                                                                                                        price)

                            # Если товара нет — создаём
                            if parsed_item_name not in self.parsed_data:
                                self.parsed_data[index - 1] = {'raw_name': item,
                                                               'parsed_name': parsed_item_name,
                                                               'region': [parsed_item_region],
                                                               'content': {}}

                            if raw_item_name not in new_positions_json_data:
                                new_positions_json_data[raw_item_name] = {"parsed_name": [parsed_item_name]}
                            elif parsed_item_name not in new_positions_json_data[raw_item_name]["parsed_name"]:
                                new_positions_json_data[raw_item_name]["parsed_name"].append(parsed_item_name)

        # Сохраняем все новые позиции в JSON
        if new_positions_json_data:
            self.save_to_json(new_positions_json_data,
                              f'{self.new_positions_json_dir}/{self.file_path.stem}_dictionary')
        return self.parsed_data


raw_data_path = '../Raw_Data/our_price.csv'
parser = OurPriceParser(raw_data_path)

parser.execute()
