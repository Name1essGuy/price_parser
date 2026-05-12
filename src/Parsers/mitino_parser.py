from abc import ABC
from base_parser import BaseParser
import csv
import re
import variables
import base_item
from typing import Dict, List


class MitinoParser(BaseParser, ABC):
    """Парсер прайса от поставщика Митино"""

    headline_manufacturer = None
    headline_manufacturer_pattern = r'\*([^*]+)\*'

    # Константы для маппинга эмодзи в цвета
    EMOJI_TO_COLOR = {
        '⚫': 'black',
        '⚪': 'white',
        '💖': 'pink',
        '🟢': 'green',
        '🩵': 'blue',
        '🔵': 'blue',
        '⚙': 'grey',
        '🟣': 'violet',
        '🟡': 'yellow',
        '⭐': 'gold',
        '🟠': 'orange',
        '❤': 'red',
        '🔴': 'red',
        '🟤': 'brown',
        '\U0001fa76': 'grey'
    }

    # Константы для поиска цвета
    COLOR_EMOJIS = ['⚫', '⚪', '💖', '🟢', '🩵', '🔵', '⚙', '🟣', '🟡', '⭐', '🟠', '❤', '🟤', '🩶️']

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для пропуска позиций
    SKIP_TRIGGER_EMOJIS = ['🌀', '🔌', '💻', '🖱', '🖊️', '⚡', '💫', '💯', '⌨', '🏠', '📷', '☘', '🔨', '💦', '🔆']
    SKIP_PATTERNS = ['MHFD4', 'MHFH4', 'Dual Sim', 'eSim', 'Sim+eSim', 'AUX', 'книга', 'царапинка', 'СЗУ',
                     'MacBook', 'Dyson', 'Asus', 'Мощность', 'PS5', 'DJI', 'GARMIN', 'Oscal', 'Unihertz', 'Nubia',
                     'BV ', 'JBL', 'Sony', 'Marshall', 'AKG', 'RedMagic', 'Pencil']

    # Константы для удаления из строки
    EXCLUDED_EMOJIS = ['💎', '⌚', '👍', '🎧', '❗', '️', '🆕', '🔥', '🚀', '🍋', '🍎', '🖤', '📹', '🎼']
    EXCLUDED_WORDS = ['Планшет', 'Игровой планшет', 'дисплей', 'PaperMatte']

    def line_validation(self, line):

        # Определение блока производителя
        if re.search(self.headline_manufacturer_pattern, line):
            self.determine_headline_manufacturer(line)
            return False

        if any(emoji in line for emoji in self.SKIP_TRIGGER_EMOJIS) or \
                any(pattern in line for pattern in self.SKIP_PATTERNS) or \
                ('-' not in line) or \
                ('—' in line):
            return False
        return True

    def determine_headline_manufacturer(self, line):
        match = re.search(self.headline_manufacturer_pattern, line)
        result = match.group(1)
        self.headline_manufacturer = result

    def line_cleaner(self, line):
        result = line
        for emoji in self.EXCLUDED_EMOJIS:
            result = result.replace(emoji, '')
        for word in self.EXCLUDED_WORDS:
            result = result.replace(word, '')
        return result.strip()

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

        if not manufacturer:
            if self.headline_manufacturer in manufacturers.keys() and \
                    model in manufacturers[self.headline_manufacturer]:
                manufacturer = self.headline_manufacturer
            else:
                for manufacturer_name, model_list in manufacturers.items():
                    for model_name in model_list:
                        if len(model_name) > len(standardized_model_name):
                            manufacturer = manufacturer_name
                            standardized_model_name = model_name

        print(f'        standardized_model_name = {standardized_model_name} model = {model}')

        return manufacturer if manufacturer else f'Unknown_manufacturer'

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        flags = []
        for flag_code, country in self.EMOJI_TO_COUNTRY.items():
            if flag_code in line:
                flags.append(country)
                line = line.replace(flag_code, '')
        if len(flags) < 1:
            flags.append('')

        # Сбор всех цветов позиции
        colors = []
        # for color_emoji in self.COLOR_EMOJIS:
        #     if color_emoji in line:
        #         colors.append(color_emoji)
        #         line = line.replace(color_emoji, '')

        for color_emoji, color in self.EMOJI_TO_COLOR.items():
            if color_emoji in line:
                colors.append(color)
                line = line.replace(color_emoji, '')
        if len(colors) < 1:
            colors.append('Unknown_color')

        # Извлечение модели и цены (С удалением любых символов, кроме цифр из цены)
        model_part, price_part = line.rsplit('-', 1)
        price_digits = re.sub(r'\D', '', price_part)
        price_int = int(price_digits)
        model = ' '.join(model_part.split()).strip()
        model, memory = self.extract_memory(model)

        if not memory:
            memory = None

        if flags:
            for flag in flags:
                for color in colors:
                    yield [model, memory, color, flag, price_int]

    def parse(self) -> list[list[str | int]]:
        self.parsed_data = []
        for item in self.raw_data:
            if self.line_validation(item):
                clean_item = self.line_cleaner(item)
                # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                self.parsed_data.append([item])
                # ==========================
                print(f"Обрабатываем: {clean_item}")
                for model, memory, color, region, price in self.line_parser(clean_item):
                    if 'с клавиатурой' in item.lower():
                        model = f'{model} (С клавиатурой)'
                    manufacturer, model = self.standardize_model_name(model, memory)
                    self.parsed_data.append(self.csv_list_crafter(manufacturer, model, memory, color, region, price))
                # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                self.parsed_data.append([])
                # ==========================
        return self.parsed_data
        pass


raw_data_path = '../Raw_Data/Митино.txt'
parser = MitinoParser(raw_data_path)

parser.execute()
