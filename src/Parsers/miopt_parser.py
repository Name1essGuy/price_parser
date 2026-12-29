from abc import ABC
from base_parser import BaseParser
import variables
import re
from typing import Dict


class MiOptParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    REPLACE_PATTERNS = ['NFC']

    SKIP_PATTERNS = ['Slim', 'ViVO', 'Huawei SE  Pad SE 11.5', 'Hayluo', 'тонкий каробка']

    CHANGE_COLOR = {'X5C 4/64GB': {'blue': 'green'},
                    'X7D 8/256GB': {'grey': 'silver'},
                    'GT 30 Pro': {'grey': 'black'},
                    'Pad X8B': {'black': 'grey'}}

    CHANGE_REGION = {'60X 3/64GB': 'RU'}

    def line_validation(self, line) -> bool:

        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        if '₽' in line:
            return True

        if any(char.isdigit() for char in line):
            return True

        return False

    def line_cleaner(self, line) -> str:
        """Очистка строки от мусора"""
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)

        for pattern in self.REPLACE_PATTERNS:
            result = result.replace(pattern, '')
        return result

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Выделяет цену из строки и возвращает очищенную строку и цену.

        Args:
            line: Строка вида "Honor X5C 4/64GB Gray 6000₽🇷🇺"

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

        # Извлекаем цену с символом ₽
        price_with_ruble = line[start:ruble_pos + 1]

        # Извлекаем только цифры для цены
        price_value = ''.join(filter(str.isdigit, price_with_ruble))
        price = int(price_value) if price_value else 0

        # Очищаем строку: удаляем цену с символом ₽
        cleaned_line = line[:start] + line[ruble_pos + 1:]

        return cleaned_line.strip(), price

    def extract_regions(self, line: str, region_pool: dict) -> tuple[str, list[str] | None]:
        regions = []
        redacted_line = line
        for flag_code, country in region_pool.items():
            if flag_code in redacted_line:
                regions.append(country)
                redacted_line = redacted_line.replace(flag_code, '')
        if len(regions) < 1:
            regions = None

        # Меняем цвета для некоторых позиций
        for key, region_map in self.CHANGE_REGION.items():
            if key.lower() in redacted_line.lower():
                if regions is None:
                    regions = [region_map]
                    break

        return redacted_line.strip(), regions

    def parse(self) -> Dict:
        self.parsed_data = {}
        new_positions_json_data = {}
        for item in self.raw_data:
            if self.line_validation(item):

                if '₽' not in item:
                    model_part = item
                elif '₽' in item and model_part:
                    item = f'{model_part} {item}'
                    model_part = None

                if not model_part:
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
                        for model, memory, color, region, price in self.line_parser(raw_item_name, item_regions,
                                                                                    item_price):
                            manufacturer, model = self.standardize_model_name(model, memory)
                            parsed_item_name, parsed_item_region, parsed_item_price = self.data_crafter(manufacturer,
                                                                                                        model, memory,
                                                                                                        color, region,
                                                                                                        price)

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
            self.save_to_json(new_positions_json_data,
                              f'{self.new_positions_json_dir}/{self.file_path.stem}_dictionary')
        return self.parsed_data


raw_data_path = '../Raw_Data/MiOpt.txt'
parser = MiOptParser(raw_data_path)

parser.execute()
