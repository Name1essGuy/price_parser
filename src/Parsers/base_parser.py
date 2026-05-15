from abc import ABC, abstractmethod
from pathlib import Path
import variables
import csv
import re
import json
import os
from datetime import datetime


class BaseParser(ABC):

    def __init__(self, file_path: str | Path, output_dir: Path = Path("../Parsed_Data"), json_dump_output: Path = Path("../Data/Dictionaries/New")):
        timestamp = datetime.now().strftime("%Y-%m-%d")
        self.file_path = Path(file_path)
        self.raw_data: list[str] | None = None
        self.parsed_data: list[list[str | int]] | None = None
        self.output_dir = output_dir / timestamp
        self.output_file = self.output_dir / f"{self.file_path.stem}_parsed.csv"
        self.json_dump_output = json_dump_output
        self.approved_dictionary_path = Path(f'./../Data/Dictionaries/Approved/{self.file_path.stem}_approved.json')
        self.approved_dictionary = {}
        self.load_approved_dictionary()

    def read_file(self) -> list[str]:
        """Чтение файла в сыром виде - возвращает список строк"""
        with open(self.file_path, 'r', encoding='utf-8-sig') as file:
            self.raw_data = [
                line.rstrip('\n')
                for line in file
                if line.rstrip('\n')
            ]
        return self.raw_data

    def write_file(self) -> None:
        """Запись распаршеных данных в файл формата csv"""
        output_dir = os.path.dirname(self.output_file)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        with open(self.output_file, "w", newline='', encoding='utf-8-sig') as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerows(self.parsed_data)

    def load_approved_dictionary(self):
        if os.path.exists(self.approved_dictionary_path):
            with open(self.approved_dictionary_path, 'r', encoding='utf-8-sig') as file:
                self.approved_dictionary = json.load(file)
        else:
            print(f'Файл {self.approved_dictionary_path} не найден')

    @property
    def get_parsed_data(self):
        return self.parsed_data

    @property
    def get_supplier_name(self):
        return self.file_path.stem

    def create_approved_dict(self, data) -> None:
        """Сохраняет JSON"""
        with open(f'{self.json_dump_output}/{self.file_path.stem}.json', 'w', encoding='utf-8-sig') as file:
            json.dump(data, file, ensure_ascii=False, indent=2, sort_keys=True)

    @abstractmethod
    def line_validation(self, line) -> bool:
        return True

    @abstractmethod
    def line_cleaner(self, line) -> str:
        pass

    def check_approved_position(self, item_name: str) -> list[str] | str | None:
        """
        Проверяет, есть ли позиция в утвержденном словаре.
        Возвращает:
        - список строк, если в словаре список (несколько регионов)
        - строку, если в словаре строка (один регион)
        - None, если позиция не найдена
        """
        if item_name in self.approved_dictionary:
            return self.approved_dictionary[item_name]
        return None

    @abstractmethod
    def remove_price(self, line: str) -> tuple[str, int]:
        pass

    def extract_memory(self, model: str) -> tuple[str, str | None]:
        """Извлекает память из модели и возвращает (модель_без_памяти, память)"""

        # 1. Паттерн: цифры/цифры + опционально Gb/Tb (пример: 12/256gb, 8/1Tb)
        memory_match = re.search(r'(\d+/\d+)\s*(GB?|TB?)?\b', model, re.IGNORECASE)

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
                _, second_part = memory.split('/')
                if second_part in ('1', '2'):
                    memory = f"{memory}TB"
                else:
                    memory = f"{memory}Gb"

            model_clean = model.replace(memory_match.group(0), '').strip()
            model_clean = ' '.join(model_clean.split())
            return model_clean, memory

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

    def csv_list_crafter(self, manufacturer, model, memory, color, region, price) -> list[str, int]:
        """Возвращает список для записи в csv файл. Добавляет в список только те перенные, которые определены и
        цену"""
        parts = [str(x) for x in (manufacturer, model, memory, color, region) if x is not None]
        return [' '.join(parts), price]

    def mapping_value_search(self, model: str, mapping: dict) -> dict | None:
        result = {}

        for manufacturer_name, models in mapping.items():
            # Поиск в значениях
            for element in models:
                if isinstance(element, dict):
                    sorted_keys = sorted(element.keys(), key=len, reverse=True)

                    for model_standardized_name, synonyms in element.items():
                        for synonym in synonyms:
                            synonym_formatted = synonym.lower().replace(' ', '')
                            if synonym_formatted in model.lower().replace(' ', ''):
                                if manufacturer_name.strip() not in result.keys():
                                    result[manufacturer_name.strip()] = [synonym]
                                else:
                                    result[manufacturer_name.strip()].append(synonym)

                    # Поиск в ключах
                    for model_standardized_name in sorted_keys:
                        model_standartized_name_formatted = model_standardized_name.lower().replace(' ', '')
                        if model_standartized_name_formatted in model.lower().replace(' ', ''):
                            if manufacturer_name.strip() not in result.keys():
                                result[manufacturer_name.strip()] = [model_standardized_name]
                            else:
                                result[manufacturer_name.strip()].append(model_standardized_name)

        return result if result else None

    def determine_manufacturer(self, manufacturers: dict, model: str, memory: str):
        manufacturer = None
        standardized_model_name = ''
        if 'Apple' in manufacturers.keys():
            if memory and '/' not in memory:
                for element in sorted(manufacturers['Apple'], key=len, reverse=True):
                    if element.lower().replace(' ', '') in model.lower().replace(' ', ''):
                        manufacturer = 'Apple'
                        # standardized_model_name = element
        elif 'Apple' in manufacturers.keys() and not memory:
            for element in sorted(manufacturers['Apple'], key=len, reverse=True):
                if element.lower().replace(' ', '') in model.lower().replace(' ', ''):
                    manufacturer = 'Apple'
        elif 'Apple' in manufacturers:
            manufacturers.pop('Apple')

        for manufacturer_name, model_list in manufacturers.items():
            for model_name in model_list:
                if len(model_name) > len(standardized_model_name):
                    manufacturer = manufacturer_name
                    standardized_model_name = model_name

        # print(f'        standardized_model_name = {standardized_model_name} model = {model}')

        return manufacturer

    def format_model_name(self, manufacturer: str | None, model: str | None, mapping: dict[str, list[dict | str]]):
        result = ''
        result_list = []
        # print(f'        Перед format: manufacturer: {manufacturer} model: {model}')

        if not model or not manufacturer:
            return f'Unknown_model_name:({model})'

        for element in mapping[manufacturer]:
            if isinstance(element, dict):
                lower_keys = [k.lower() for k in element.keys()]
                # Поиск точного совпадения
                if model.lower() in lower_keys:
                    standardized_model_name = next(k for k in element.keys() if k.lower() == model.lower())
                    result = standardized_model_name
                    # print(f'        Точное совпадение найдено: {result}')
                    break

                # Если не найдено, то перебираем
                if result == '':
                    for standardized_model_name, synonyms in element.items():

                        if standardized_model_name.lower().replace(' ', '') in model.lower().replace(' ', ''):
                            result_list.append(standardized_model_name)

                        for synonym in synonyms:
                            if synonym.lower().replace(' ', '') in model.lower().replace(' ', ''):
                                result_list.append(synonym)

                    # print(f'        result_list = {result_list}')

                    for estimated_model in result_list:
                        if len(estimated_model) > len(result):
                            result = estimated_model

                    for standardized_model_name, synonyms in element.items():
                        for synonym in synonyms:
                            if result == synonym:
                                result = standardized_model_name

        # print(f'        Во время format: manufacturer = {manufacturer} result = {result}')

        return result if result != '' else None

    def standardize_model_name(self, model, memory) -> tuple[str, str]:
        manufacturer_mapping = variables.MANUFACTURER_MAPPING
        manufacturer = None
        standardized_model = None
        estimated_manufacturers = None

        for key in manufacturer_mapping.keys():
            if key.lower() in model.lower():
                manufacturer = key
                standardized_model = self.format_model_name(manufacturer, (re.sub(re.escape(manufacturer), '', model,
                                                                                  flags=re.IGNORECASE).strip()),
                                                            manufacturer_mapping)

        if not manufacturer:
            estimated_manufacturers = self.mapping_value_search(model, manufacturer_mapping)
            if estimated_manufacturers:
                manufacturer = self.determine_manufacturer(estimated_manufacturers, model, memory)
                standardized_model = self.format_model_name(manufacturer, model, manufacturer_mapping)

        # print(f'        После format: manufacturer: {manufacturer} model: {standardized_model}')
        return manufacturer if manufacturer else 'Unknown_manufacturer', standardized_model if standardized_model else f'Unknown_model_name:({model})'

    def standardize_model_name_old(self, model, memory) -> tuple[str, str]:
        """ Приводит название модели к единому стандартному и извлекает/определяет производителя"""
        # Загрузка маппинга производителя и моделей
        manufacturer_mapping = variables.MANUFACTURER_MAPPING
        manufacturer = None
        standardized_model = None

        # ======================= Для тестов =======================
        samsung_mapping = {
            'S25': [],
        }

        iphone_mapping = {
            'AirPods 4': [],
        }

        test_mapping = {
            'Samsung': [samsung_mapping],
            'Apple': [iphone_mapping]
        }

        # ====================================================

        # Поиск явного производителя в названии модели
        for key in manufacturer_mapping.keys():
            if key.lower() in model.lower():
                manufacturer = key

        # Если производитель не был найден, то определяем по названию модели
        if not manufacturer:
            for manufacturer_name, models in manufacturer_mapping.items():
                # for manufacturer_name, models in test_mapping.items():
                for element in models:

                    # Если элемент - маппинг моделей
                    if isinstance(element, dict):
                        sorted_keys = sorted(element.keys(), key=len, reverse=True)

                        # Ищем название в значениях (синонимах) маппинга
                        for model_standardized_name, synonyms in element.items():
                            for synonym in synonyms:
                                synonym_formatted = synonym.lower().replace(' ', '')
                                if synonym_formatted in model.lower().replace(' ', ''):
                                    # Определяем айфоны по наличию '/' в памяти
                                    if ('iPhone'.lower() in synonym_formatted and '/' not in memory) \
                                            or (manufacturer_name == 'Apple' and not memory):
                                        manufacturer = manufacturer_name.strip()
                                        standardized_model = model_standardized_name
                                        break
                                    elif manufacturer_name != 'Apple':
                                        manufacturer = manufacturer_name
                                        standardized_model = model_standardized_name
                                        break

                        # Если не нашли, то ищем явное название внутри модели
                        if not manufacturer:
                            for model_standardized_name in sorted_keys:
                                model_standartized_name_formatted = model_standardized_name.lower().replace(' ', '')
                                if model_standartized_name_formatted in model.lower().replace(' ', ''):
                                    # Определяем айфоны по наличию '/' в памяти
                                    if ('iPhone'.lower() in model_standardized_name.lower() and '/' not in memory) \
                                            or (manufacturer_name == 'Apple' and not memory):
                                        manufacturer = manufacturer_name.strip()
                                        standardized_model = model_standardized_name
                                        break
                                    elif manufacturer_name != 'Apple':
                                        manufacturer = manufacturer_name
                                        standardized_model = model_standardized_name
                                        break

        return manufacturer if manufacturer else 'Unknown', standardized_model if standardized_model else model.strip()

    def determine_color_old(self, line: str, color_pool: dict) -> tuple[str, tuple[str] | str | None]:
        """Определяет цвет из строки и возвращает (цвет, оставшаяся_строка)"""

        normalized_line = line.lower().replace(' ', '')

        candidates = []
        for color_key, synonyms in color_pool.items():
            norm_key = color_key.lower().replace(' ', '')
            if norm_key:
                candidates.append((len(norm_key), norm_key, color_key, True, color_key))

            for synonym in synonyms:
                norm_syn = synonym.lower().replace(' ', '')
                if norm_syn:
                    candidates.append((len(norm_syn), norm_syn, synonym, False, color_key))

        candidates.sort(key=lambda x: x[0], reverse=True)

        best_match = None
        best_match_original = None
        best_color_key = None
        best_start = None
        best_end = None

        original_line = line

        for length, norm_candidate, original_candidate, is_key, color_key in candidates:
            pattern_parts = []
            for char in original_candidate:
                if char == ' ':
                    pattern_parts.append(r'\s+')
                else:
                    pattern_parts.append(re.escape(char))
            pattern_word = r'(?<!\w)' + r''.join(pattern_parts) + r'(?!\w)'

            match = re.search(pattern_word, original_line, re.IGNORECASE)

            if not match:
                pattern_anywhere = r''.join(pattern_parts)
                match = re.search(pattern_anywhere, original_line, re.IGNORECASE)

            if match:
                best_match = match.group()
                best_match_original = original_candidate
                best_color_key = color_key
                best_start = match.start()
                best_end = match.end()
                break

        if not best_match:
            return line, None

        cleaned_line = line[:best_start] + line[best_end:]

        cleaned_line = re.sub(r'\s+', ' ', cleaned_line).strip()

        return cleaned_line, best_color_key

    def determine_color(self, line: str, color_pool: dict) -> tuple[str, tuple[str] | str | None]:
        """Определяет цвет из строки и возвращает (цвет, оставшаяся_строка)"""

        # Список исключений (слова, которые не должны считаться цветами)
        COLOR_EXCEPTIONS = ['redmi']

        normalized_line = line.lower().replace(' ', '')

        candidates = []
        for color_key, synonyms in color_pool.items():
            norm_key = color_key.lower().replace(' ', '')
            if norm_key:
                candidates.append((len(norm_key), norm_key, color_key, True, color_key))

            for synonym in synonyms:
                norm_syn = synonym.lower().replace(' ', '')
                if norm_syn:
                    candidates.append((len(norm_syn), norm_syn, synonym, False, color_key))

        candidates.sort(key=lambda x: x[0], reverse=True)

        best_match = None
        best_match_original = None
        best_color_key = None
        best_start = None
        best_end = None

        original_line = line

        for length, norm_candidate, original_candidate, is_key, color_key in candidates:
            pattern_parts = []
            for char in original_candidate:
                if char == ' ':
                    pattern_parts.append(r'\s+')
                else:
                    pattern_parts.append(re.escape(char))
            pattern_word = r'(?<!\w)' + r''.join(pattern_parts) + r'(?!\w)'

            match = re.search(pattern_word, original_line, re.IGNORECASE)

            if not match:
                pattern_anywhere = r''.join(pattern_parts)
                match = re.search(pattern_anywhere, original_line, re.IGNORECASE)

            if match:
                # Проверка на исключения
                matched_text = match.group().lower()
                should_skip = False

                # Если нашли "red", проверяем, не является ли это частью "redmi"
                if color_key.lower() == 'red':
                    # Проверяем контекст вокруг совпадения
                    context_start = max(0, match.start() - 5)
                    context_end = min(len(original_line), match.end() + 5)
                    context = original_line[context_start:context_end].lower()

                    # Если рядом есть "mi" или слово целиком "redmi"
                    if 'redmi' in context:
                        should_skip = True

                if not should_skip:
                    best_match = match.group()
                    best_match_original = original_candidate
                    best_color_key = color_key
                    best_start = match.start()
                    best_end = match.end()
                    break

        if not best_match:
            return line, None

        cleaned_line = line[:best_start] + line[best_end:]
        cleaned_line = re.sub(r'\s+', ' ', cleaned_line).strip()

        return cleaned_line, best_color_key

    def determine_regions(self, line: str, region_pool: dict) -> tuple[str, tuple[str] | None]:
        flags = []
        redacted_line = line
        for flag_code, country in region_pool.items():
            if flag_code in redacted_line:
                flags.append(country)
                redacted_line = redacted_line.replace(flag_code, ' ')
        if len(flags) < 1:
            flags = None
        return redacted_line, flags

    @abstractmethod
    def save_to_json(self, data):
        pass

    @abstractmethod
    def line_parser(self, line):
        pass

    def parse(self) -> list[list[str | int]]:
        self.parsed_data = []
        new_positions_json_data = {}

        for item in self.raw_data:
            if self.line_validation(item):
                clean_item = self.line_cleaner(item)
                item_name, item_price = self.remove_price(item)
                is_approved = self.check_approved_position(item_name)

                if is_approved:
                    # Если это список (несколько регионов)
                    if isinstance(is_approved, list):
                        for approved_name in is_approved:
                            self.parsed_data.append([approved_name, item_price])
                    else:
                        # Если это строка (один регион)
                        self.parsed_data.append([is_approved, item_price])
                else:
                    variants = []
                    for model, memory, color, region, price in self.line_parser(clean_item):
                        manufacturer, model = self.standardize_model_name(model, memory)
                        crafted_csv = self.csv_list_crafter(manufacturer, model, memory, color, region, price)
                        variants.append(crafted_csv[0])
                        self.parsed_data.append(crafted_csv)

                    # Сохраняем все варианты в JSON
                    if variants:
                        new_positions_json_data[item_name] = variants if len(variants) > 1 else variants[0]

        if new_positions_json_data:
            self.create_approved_dict(new_positions_json_data)
        return self.parsed_data

    # TODO Дописать валидацию
    def validate(self, manufacturer: str, model: str, memory: str | None, color: str, region: str, price: int) -> bool:
        """Проверка данных после парсинга"""
        manufacturers = None
        if manufacturer not in manufacturers:
            return False

        if not model:
            return False

        if memory:
            pattern = r'\d+(?:/\d+)?[GT]B'

            pass

        if color:
            pass

        if region:
            pass

        if price:
            pass
        return True

    # TODO Дописать выполнение цикла
    def execute(self) -> bool:
        """Выполнение полного цикла парсинга"""
        self.read_file()
        self.parsed_data = self.parse()
        self.write_file()
        return True
