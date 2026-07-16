from abc import ABC, abstractmethod
from pathlib import Path
import variables
import csv
import re
import json
import os
from datetime import datetime
from typing import Dict


class BaseParser(ABC):

    def __init__(self, file_path: str | Path, output_dir: Path = Path("../Parsed_Data"),
                 new_positions_json_dir: Path = Path("../Data/Dictionaries/New")):
        timestamp = datetime.now().strftime("%Y-%m-%d")

        self.file_path = Path(file_path)
        self.raw_data: list[str] | None = None
        self.parsed_data: Dict | None = None

        # Пути
        self.output_dir = output_dir / timestamp
        self.output_file = self.output_dir / f"{self.file_path.stem}"
        self.new_positions_json_dir = new_positions_json_dir
        self.approved_dictionary_path = Path(f'./../Data/Dictionaries/Approved/{self.file_path.stem}_approved.json')
        self.approved_dictionary = {}

        # Загрузка данных
        self.load_approved_dictionary()

        # СОЗДАЁМ ПАПКУ
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константа для смены цвета у некоторых позиций. Переопределяется в наследниках.
    # Пример данных: {'Название_модели': {'Какой_цвет_меняем': 'Каким_заменяем'}}
    CHANGE_COLOR = {}

    def read_file(self) -> list[str]:
        """Чтение файла в сыром виде - возвращает список строк"""
        with open(self.file_path, 'r', encoding='utf-8-sig') as file:
            self.raw_data = [
                line.rstrip('\n')
                for line in file
                if line.rstrip('\n')
            ]
        return self.raw_data

    # TODO: DEPRECATED, изменить все записи на json
    def save_to_csv(self) -> None:
        """Запись распаршеных данных в файл формата csv"""
        with open(self.output_file, "w", newline='', encoding='utf-8-sig') as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerows(self.parsed_data)

    def save_to_json(self, data, file_path):
        """Сохраняет JSON"""
        with open(f'{file_path}.json', 'w', encoding='utf-8-sig') as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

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
        with open(f'{self.new_positions_json_dir}/{self.file_path.stem}.json', 'w', encoding='utf-8-sig') as file:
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
        print(f'item_name = {item_name}')
        if item_name in self.approved_dictionary.keys():
            return self.approved_dictionary[item_name]
        return None

    @abstractmethod
    def extract_price(self, line: str) -> tuple[str, int]:
        pass

    def extract_memory_old(self, model: str) -> tuple[str, str | None]:
        """Извлекает память из модели и возвращает (модель_без_памяти, память)"""

        # 1. Паттерн: цифры/цифры + опционально Gb/Tb (пример: 12/256gb, 8/1Tb)
        memory_match = re.search(r'(\d+/\d+)\s*(GB?|TB?)?\b', model, re.IGNORECASE)

        if memory_match:
            memory = memory_match.group(1)  # Берем "12/256" или "8/1"
            unit = memory_match.group(2) if memory_match.group(2) else ''

            if '1024' in memory:
                memory = memory.replace('1024', '1')
                unit = 'TB'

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

    def extract_memory(self, model: str) -> tuple[str, str | None]:
        """Извлекает память из модели и возвращает (модель_без_памяти, память)"""

        # 1. Паттерн: цифры/цифры + опционально Gb/Tb (пример: 12/256gb, 8/1Tb)
        memory_match = re.search(r'(\d+/\d+)\s*(GB?|TB?)?\b', model, re.IGNORECASE)

        if memory_match:
            memory = memory_match.group(1)  # Берем "12/256" или "8/1"
            unit = memory_match.group(2) if memory_match.group(2) else ''

            if '1024' in memory:
                memory = memory.replace('1024', '1')
                unit = 'TB'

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
        # Игнорируем " 5G ", " 5g ", " 5G" и " 5g"
        # Сначала проверяем, не является ли это " 5G" или " 5g"
        if re.search(r'\s5[Gg]\b', model):
            # Удаляем " 5G" или " 5g" из строки для поиска
            temp_model = re.sub(r'\s5[Gg]\b', '', model)
        else:
            temp_model = model

        memory_match = re.search(r'(\d+(?:\.\d+)?)\s*(GB?|TB?)\b', temp_model, re.IGNORECASE)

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

    def extract_regions(self, line: str, region_pool: dict) -> tuple[str, list[str] | None]:
        regions = []
        redacted_line = line
        for flag_code, country in region_pool.items():
            if flag_code in redacted_line:
                regions.append(country)
                redacted_line = redacted_line.replace(flag_code, '')
        if len(regions) < 1:
            regions = None
        return redacted_line.strip(), regions

    def extract_colors(self, line: str, color_pool: dict) -> tuple[str, tuple[str] | str | None]:
        """Определяет цвет из строки и возвращает (цвет, оставшаяся_строка)"""

        # Список исключений (слова, которые не должны считаться цветами)
        COLOR_EXCEPTIONS = ['redmi', 'blackview']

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

                # Проверяем все исключения
                for exception in COLOR_EXCEPTIONS:
                    # Проверяем контекст вокруг совпадения
                    context_start = max(0, match.start() - len(exception))
                    context_end = min(len(original_line), match.end() + len(exception))
                    context = original_line[context_start:context_end].lower()

                    # Проверяем, является ли найденное слово частью исключения
                    if exception in context:
                        # Проверяем точное совпадение с исключением в позиции match
                        exception_start = context.find(exception)
                        if exception_start != -1:
                            # Вычисляем глобальную позицию исключения
                            global_exception_start = context_start + exception_start
                            global_exception_end = global_exception_start + len(exception)

                            # Проверяем пересечение с найденным совпадением
                            if (match.start() >= global_exception_start and
                                    match.end() <= global_exception_end):
                                should_skip = True
                                break

                            # Проверяем частичное пересечение
                            if (match.start() < global_exception_end and
                                    match.end() > global_exception_start):
                                # Если это часть исключения, пропускаем
                                should_skip = True
                                break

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

        # Меняем цвета для некоторых позиций
        if self.CHANGE_COLOR:
            for key, color_map in self.CHANGE_COLOR.items():
                if key.lower() in cleaned_line.lower():
                    for color in color_map:
                        if color == best_color_key:
                            best_color_key = color_map[color]
                            break

        return cleaned_line, best_color_key

    def csv_list_crafter(self, manufacturer, model, memory, color, region, price) -> list[str, int]:
        """Возвращает список для записи в csv файл. Добавляет в список только те перенные, которые определены и
        цену"""
        parts = [str(x) for x in (manufacturer, model, memory, color, region) if x is not None]
        return [' '.join(parts), price]

    def data_crafter(self, manufacturer, model, memory, color, region, price) -> tuple:
        parts = [str(x) for x in (manufacturer, model, memory, color) if x is not None]
        return ' '.join(parts), region if region else None, price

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

        return manufacturer

    def format_model_name(self, manufacturer: str | None, model: str | None, mapping: dict[str, list[dict | str]]):
        result = ''
        result_list = []

        if not model or not manufacturer:
            return f'Unknown_model_name:({model})'

        for element in mapping[manufacturer]:
            if isinstance(element, dict):
                lower_keys = [k.lower() for k in element.keys()]
                # Поиск точного совпадения
                if model.lower() in lower_keys:
                    standardized_model_name = next(k for k in element.keys() if k.lower() == model.lower())
                    result = standardized_model_name
                    break

                # Если не найдено, то перебираем
                if result == '':
                    for standardized_model_name, synonyms in element.items():

                        if standardized_model_name.lower().replace(' ', '') in model.lower().replace(' ', ''):
                            result_list.append(standardized_model_name)

                        for synonym in synonyms:
                            if synonym.lower().replace(' ', '') in model.lower().replace(' ', ''):
                                result_list.append(synonym)


                    for estimated_model in result_list:
                        if len(estimated_model) > len(result):
                            result = estimated_model

                    for standardized_model_name, synonyms in element.items():
                        for synonym in synonyms:
                            if result == synonym:
                                result = standardized_model_name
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

        return manufacturer if manufacturer else 'Unknown_manufacturer', standardized_model if standardized_model else f'Unknown_model_name:({model})'

    def line_parser(self, line: str, regions: list[str], price: int):
        """Генератор комбинаций региона и цвета для позиции"""

        # Экстракция цвета
        line, color = self.extract_colors(line, self.COLOR)

        # Экстракция памяти
        model, memory = self.extract_memory(line)


        if not memory:
            memory = None

        if not color:
            color = None

        if isinstance(color, list):
            if regions:
                for region in regions:
                    for a_color in color:
                        yield [model, memory, a_color, region, price]
            else:
                for a_color in color:
                    yield [model, memory, a_color, regions, price]

        else:
            if regions:
                for region in regions:
                    yield [model, memory, color, region, price]
            else:
                yield [model, memory, color, regions, price]

    def parse(self) -> Dict:
        # Переменные
        self.parsed_data = {}           # Финальные распаршенные позиции (JSON)
        new_positions_json_data = {}    # Позиции, которых нет в одобренном словаре (JSON)

        # Парс
        for item in self.raw_data:
            item = item.replace('—', '–')       # Чтобы было проще обрабатывать цену

            # Валидация строки
            if self.line_validation(item):

                # Преобразовываем строку
                clean_item = self.line_cleaner(item)                                   # Очистка от мусора
                raw_string, item_price = self.extract_price(clean_item)                # Экстракция цены
                raw_item_name, item_regions = self.extract_regions(raw_string,
                                                               self.EMOJI_TO_COUNTRY)  # Экстракция регионов
                is_approved = self.check_approved_position(raw_item_name)              # Проверка по одобренному словарю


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
                    for model, memory, color, region, price in self.line_parser(raw_item_name, item_regions, item_price):
                        manufacturer, model = self.standardize_model_name(model, memory)
                        parsed_item_name, parsed_item_region, parsed_item_price = self.data_crafter(manufacturer, model, memory, color, region, price)

                        # Если товара нет — создаём
                        if parsed_item_name not in self.parsed_data:
                            self.parsed_data[parsed_item_name] = {"content": {}}

                        # Работаем с content
                        content = self.parsed_data[parsed_item_name]["content"]

                        # Если региона нет или цена меньше — добавляем/обновляем
                        if parsed_item_region not in content or parsed_item_price < content[parsed_item_region]:
                            content[parsed_item_region] = parsed_item_price

                        if raw_item_name not in new_positions_json_data:
                            new_positions_json_data[raw_item_name] = {"parsed_name": [parsed_item_name]}
                        elif parsed_item_name not in new_positions_json_data[raw_item_name]["parsed_name"]:
                            new_positions_json_data[raw_item_name]["parsed_name"].append(parsed_item_name)

        # Сохраняем все новые позиции в JSON
        if new_positions_json_data:
            self.save_to_json(new_positions_json_data, f'{self.new_positions_json_dir}/{self.file_path.stem}_dictionary')
        return self.parsed_data

    # def validate(self, manufacturer: str, model: str, memory: str | None, color: str, region: str, price: int) -> bool:
    #     """Проверка данных после парсинга"""
    #     manufacturers = None
    #     if manufacturer not in manufacturers:
    #         return False
    #
    #     if not model:
    #         return False
    #
    #     if memory:
    #         pattern = r'\d+(?:/\d+)?[GT]B'
    #
    #         pass
    #
    #     if color:
    #         pass
    #
    #     if region:
    #         pass
    #
    #     if price:
    #         pass
    #     return True

    def execute(self) -> bool:
        """Выполнение полного цикла парсинга"""
        self.read_file()
        self.parsed_data = self.parse()
        self.save_to_json(self.parsed_data, f'{self.output_file}')
        return True
