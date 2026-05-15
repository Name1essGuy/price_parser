from abc import ABC
from base_parser import BaseParser
import re
import variables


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
        '\U0001fa76': 'grey',
        'Black Milanese Loop': 'Black Milanese Loop',
        'Black Ti Green': 'Black Ti Green',
        'Black Ocean Band': 'Black Ocean Band',
        'Natural Milanese Loop': 'Natural Milanese Loop',
        'Black Ti Black': 'Black Ti Black'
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

    def remove_price(self, line: str) -> tuple[str, int]:
        """
        Извлекает цену из строки с товаром.
        Цена находится после последнего дефиса '-'.
        Возвращает (строка_без_цены_и_дефиса, цена)
        """
        if '-' not in line:
            raise ValueError(f"Не удалось найти цену в строке: {line}")

        # Разделяем по последнему дефису
        model_part, price_part = line.rsplit('-', 1)
        model_part = model_part.strip()
        price_part = price_part.strip()

        # Извлекаем цифры из цены
        price_digits = re.sub(r'\D', '', price_part)
        if not price_digits:
            raise ValueError(f"Не удалось найти цифры в цене: {line}")

        price = int(price_digits)

        # Очищаем модель от лишних пробелов
        model_part = re.sub(r'\s+', ' ', model_part).strip()

        return model_part, price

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


raw_data_path = '../Raw_Data/Митино.txt'
parser = MitinoParser(raw_data_path)

parser.execute()
