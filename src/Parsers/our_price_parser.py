from abc import ABC
from base_parser import BaseParser
import re
import csv
import variables


class OurPriceParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.OUR_NOMENCLATURE_REGIONS

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['Строки', 'Цена от 10шт позиция']

    def read_file(self) -> list[list[str]]:
        self.raw_data = []
        with open(self.file_path, 'r', newline='', encoding='utf-8-sig') as file:
            reader = csv.reader(file, delimiter=';')
            for row in reader:
                self.raw_data.append(row)
        return self.raw_data

    def csv_list_crafter(self, manufacturer, model, memory, color, region) -> list[str]:
        """Возвращает список для записи в csv файл. Добавляет в список только те переменные, которые определены"""
        parts = [str(x) for x in (manufacturer, model, memory, color, region) if x is not None]
        return [' '.join(parts)]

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
        return line

    def remove_price(self, line: str) -> tuple[str, int]:
        """В этом парсере нет цен, возвращаем строку и 0"""
        return line, 0

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)

        model, memory = self.extract_memory(line)

        if flags:
            for flag in flags:
                yield [model, memory, color, flag]
        else:
            yield [model, memory, color, None]

    def save_to_json(self, filepath):
            with open(filepath, 'w') as f:
                json.dump(self.data, f, indent=4)

    def parse(self) -> list[list[str]]:
        self.parsed_data = []
        new_positions_json_data = {}

        for row in self.raw_data:
            for position in row:
                if not self.line_validation(position):
                    continue

                clean_item = self.line_cleaner(position)
                is_approved = self.check_approved_position(position)

                if is_approved:
                    if isinstance(is_approved, list):
                        for approved_name in is_approved:
                            self.parsed_data.append([approved_name])
                    else:
                        self.parsed_data.append([is_approved])
                else:
                    for model, memory, color, region in self.line_parser(clean_item):
                        manufacturer, model = self.standardize_model_name(model, memory)
                        crafted = self.csv_list_crafter(manufacturer, model, memory, color, region)
                        new_positions_json_data[position] = crafted[0]
                        self.parsed_data.append(crafted)

        if new_positions_json_data:
            self.create_approved_dict(new_positions_json_data)

        return self.parsed_data

    def write_file(self) -> None:
        """Запись распаршеных данных в файл формата csv (без цен)"""
        with open(self.output_file, "w", newline='', encoding='utf-8-sig') as file:
            writer = csv.writer(file, delimiter=";")
            for row in self.parsed_data:
                writer.writerow(row)


raw_data_path = '../Raw_Data/our_price.csv'
parser = OurPriceParser(raw_data_path)

parser.execute()
