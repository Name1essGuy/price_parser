from abc import ABC
from base_parser import BaseParser
import variables
import re
from typing import Dict


class YouTakeAllParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY
    EMOJI_TO_COUNTRY['🇰🇿'] = 'RU'

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['Roborock', 'Dreame', 'Vivo', 'Vacuum', 'Power Adapter', 'Intel Core', 'мятая коробка',
                     'Цены на Все товары', 'сплит', 'Ring', 'DJI', 'Sony', 'Fujifilm', 'Iron Man edition', 'Power Bank',
                     'Galaxy Book', 'Hero', ' Asis ', ' CPO ', 'Glasses', 'Ray-Ban', 'Oakley', 'Forerunner', 'Nintendo',
                     '010-02694-04', 'HyperX', 'Harman', 'Sennheiser', 'Amazon', 'Kodak', 'Beats', 'Coros', 'GoPro',
                     'Poly Voyager', 'LG', 'Netgear', 'GARMIN', 'EcoFlow', 'DeLonghi', 'Whoop', 'Steam Machine',
                     'Insta', 'RODE', 'Dyson', 'Solar Panel', 'Plaud', 'JBL', 'Steam', 'Bose', '💻', 'Жесткий диск',
                     'Жёсткий диск', 'OPPO', 'CMF', '🔋', 'PS5', 'деффект коробки', 'Glass Xreal', 'Meta', 'Nubia']

    CHANGE_COLOR = {'A17 ': {'LightBlue': 'blue'},
                    'S25 FE ': {'JetBlack': 'black'},
                    'Flip7 ': {'JetBlack': 'black'},
                    'Fold7 ': {'JetBlack': 'black',
                               'Серый': 'grey'},
                    'Buds 3 FE': {'black': 'grey'},
                    'Fit3': {'PinkGold': 'pink'},
                    'Fold 8 Ultra': {'black': 'grey'}}

    # Константы для удаления из строки
    EXCLUDED_EMOJIS = ['•']
    EXCLUDED_SUBSTRINGS = ['От 1 шт ', 'SM-L705F']

    def line_validation(self, line) -> bool:
        if line == '':
            return False
        if '•' not in line and 'От 1 шт' not in line:
            return False
        if 'slim' in line.lower() \
                and not any(item in line.lower() for item in ['spark slim', 'note 14 pro']):
            return False
        return True

    def skip_positions_check(self, line) -> bool:
        if any(skip_pattern.lower() in line.lower() for skip_pattern in self.SKIP_PATTERNS):
            return False
        return True

    def line_cleaner(self, line) -> str:
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)

        if '•' in line:
            for region in self.EMOJI_TO_COUNTRY.keys():
                result = result.replace(region, '').strip()
            for emoji in self.EXCLUDED_EMOJIS:
                result = result.replace(emoji, '').strip()
            for substring in self.EXCLUDED_SUBSTRINGS:
                result = result.replace(substring, '').strip()
        else:
            for substring in self.EXCLUDED_SUBSTRINGS:
                result = result.replace(substring, '').strip()
            result = result.replace(' ', '')
        return result

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Извлекает цену из строки и возвращает строку без цены и цену.

        Args:
            line: Строка вида "Название товара 🇷🇺-1400"

        Returns:
            tuple: (название_без_цены, цена)
        """
        # Ищем последний дефис, перед которым стоит флаг 🇷🇺
        # Или просто ищем последний дефис в строке
        if '-' in line:
            # Разделяем по последнему дефису
            parts = line.rsplit('-', 1)
            if len(parts) == 2:
                name = parts[0].strip()
                price = int(parts[1])
                return name, price

        # Если дефиса нет, возвращаем исходную строку и цену 0
        return line.strip(), 0

    def parse(self) -> Dict:
        self.parsed_data = {}
        new_positions_json_data = {}
        full_item = None
        name_part = None

        for item in self.raw_data:
            if self.line_validation(item):

                # Конкатенация названия и цены
                if 'от 1 шт' not in item.lower():
                    name_part = self.line_cleaner(item)
                elif name_part and 'от 1 шт' in item.lower():
                    full_item = f'{name_part} {self.line_cleaner(item)}'
                    name_part = None

                if full_item and self.skip_positions_check(full_item):
                    raw_string, item_price = self.extract_price(full_item)
                    full_item = None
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
                else:
                    full_item = None

        # Сохраняем все новые позиции в JSON
        if new_positions_json_data:
            self.save_to_json(new_positions_json_data,
                              f'{self.new_positions_json_dir}/{self.file_path.stem}_dictionary')
        return self.parsed_data


raw_data_path = '../Raw_Data/YouTakeAll.txt'
parser = YouTakeAllParser(raw_data_path)

parser.execute()
