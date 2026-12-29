from abc import ABC
from base_parser import BaseParser
import re
import variables
from typing import Dict


class MiHonorParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['🛴', '🎮', 'ЧЕХОЛ', 'Станция', 'Marshall', '🔸', 'Без каробки', 'без зарядки',
                     'Зарядное устройство', 'Наушники Samsung', 'Кабель']

    # Константы для удаления из строки
    EXCLUDED_LINES = ['NEW ', '📱', '🎧']

    ADDITIONAL_REGION_POOL = {'RU': 'RU'}

    CHANGE_MEMORY = {'Pura 80 Pro': {'512'}}

    CHANGE_COLOR = {'FOLD 7': {'JetBlack': 'black'},
                    'FLIP 7': {'JetBlack': 'black'},
                    'S25 ULTRA': {'blue': 'SilverBlue',
                                  'silver': 'WhiteSilver'},
                    'SAMSUNG A17': {'LightBlue': 'blue'},
                    'X7D': {'grey': 'silver'},
                    'Станция Мини 3': {'Бирюзовый': 'Зелёный'},
                    'X5C': {'blue': 'green'},
                    'S25 FE': {'JetBlack': 'black'},
                    'Honor 600': {'beige': 'gold'},
                    'X5D Plus': {'grey': 'silver'},
                    'SAMSUNG A18': {'LightBlue': 'blue'}
                    }

    def line_validation(self, line) -> bool:

        if '₽' not in line:
            return False

        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        return True

    def line_cleaner(self, line) -> str:
        # Метки телеграмма
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)

        # Всё, что после знака рубля
        result = result[:result.index('₽') + 1]

        if any(pattern.lower() in line.lower() for pattern in self.EXCLUDED_LINES):
            for pattern in self.EXCLUDED_LINES:
                regex = re.compile(re.escape(pattern), re.IGNORECASE)
                result = regex.sub('', result)

        return result

    def extract_memory(self, model: str) -> tuple[str, str | None]:
        """Извлекает память из модели и возвращает (модель_без_памяти, память)"""

        # 1. Паттерн: цифры/цифры + опционально Gb/Tb (пример: 12/256gb, 8/1Tb)
        memory_match = re.search(r'(\d+\+\d+)\s*(GB?|TB?)?\b', model, re.IGNORECASE)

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

    def extract_price_old(self, line: str) -> tuple[str, int]:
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

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Выделяет цену из строки и возвращает очищенную строку и цену.

        Args:
            line: Строка вида "Honor X5C 4/64GB Gray 6000₽🇷🇺"

        Returns:
            Кортеж (очищенная_строка, цена_в_копейках)
        """
        # Находим позицию знака рубля
        rub_pos = line.find('₽')

        if rub_pos == -1:
            # Если знак рубля не найден, возвращаем исходную строку и 0
            return line, 0

        # Идем влево от знака рубля и собираем цифры и пробелы
        price_chars = []
        i = rub_pos - 1

        while i >= 0 and (line[i].isdigit() or line[i] == ' '):
            price_chars.append(line[i])
            i -= 1

        # Разворачиваем собранные символы и удаляем пробелы
        price_chars.reverse()
        price_str = ''.join(price_chars).replace(' ', '')

        # Преобразуем в число
        try:
            price = int(price_str)
        except ValueError:
            price = 0

        # Очищаем строку от цены
        # Находим начало цены (после последнего пробела перед ценой)
        price_start = i + 1
        # Находим конец цены (включая знак рубля)
        price_end = rub_pos + 1

        # Если после знака рубля есть флаг или другие символы, не удаляем их
        # Удаляем только часть с ценой и знаком рубля
        cleaned_line = line[:price_start] + line[price_end:].lstrip()

        return cleaned_line, price

    def extract_regions(self, line: str, region_pool: dict) -> tuple[str, list[str] | None]:
        regions = []
        redacted_line = line
        local_region_pool = region_pool.copy()
        local_region_pool |= self.ADDITIONAL_REGION_POOL
        for flag_code, country in local_region_pool.items():
            if flag_code in redacted_line:
                regions.append(country)
                redacted_line = redacted_line.replace(flag_code, '')
        if len(regions) < 1:
            regions = None

        print(f'        {redacted_line}')
        print(f'        {regions}')
        return redacted_line.strip(), regions

    def parse(self) -> Dict:
        # Переменные
        self.parsed_data = {}           # Финальные распаршенные позиции (JSON)
        new_positions_json_data = {}    # Позиции, которых нет в одобренном словаре (JSON)
        continue_flag = True
        hold_item = None

        # Парс
        for item in self.raw_data:
            item = item.replace('—', '–')       # Чтобы было проще обрабатывать цену

            if 'inoinote15' in item.lower().replace(' ', '') and '₽' not in item:
                hold_item = item
                continue_flag = False

            if hold_item and not continue_flag and 'inoinote15' not in item.lower().replace(' ', ''):
                item = f'{hold_item} {item}'
                continue_flag = True
                hold_item = None
                print(item)

            if continue_flag:
                # Валидация строки
                if self.line_validation(item):

                    # Преобразовываем строку
                    clean_item = self.line_cleaner(item)  # Очистка от мусора
                    raw_string, item_price = self.extract_price(clean_item)  # Экстракция цены
                    raw_item_name, item_regions = self.extract_regions(raw_string,
                                                                       self.EMOJI_TO_COUNTRY)  # Экстракция регионов
                    is_approved = self.check_approved_position(raw_item_name)  # Проверка по одобренному словарю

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

raw_data_path = '../Raw_Data/MiHonor.txt'
parser = MiHonorParser(raw_data_path)

parser.execute()
