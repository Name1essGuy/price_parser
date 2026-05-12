from abc import ABC
from base_parser import BaseParser
import re
import variables


class LikeMobParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['SM-', 'штук', 'AirPods Pro 2 USB-C  R', 'AirPods Pro 2 USB-C  L', 'AirPods Pro 2 USB-C Box']

    # Константы для удаления из строки
    EXCLUDED_LINES = []

    def line_validation(self, line) -> bool:
        if '-' not in line:
            return False
        if any(skip_pattern in line for skip_pattern in self.SKIP_PATTERNS):
            return False
        return True

    def line_cleaner(self, line) -> str:
        return line

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)
        # flags = []
        # for flag_code, country in self.EMOJI_TO_COUNTRY.items():
        #     if flag_code in line:
        #         flags.append(country)
        #         line = line.replace(flag_code, '')
        # if len(flags) < 1:
        #     flags = None

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)
        # color = None
        # for color_name, synonyms in self.COLOR.items():
        #     for synonym in synonyms:
        #         if synonym.lower().replace(' ', '') in line.lower().replace(' ', ''):
        #             color = color_name
        #             # line = re.sub(re.escape(synonym), '', line, flags=re.IGNORECASE).strip()
        #             pattern = r'\s*'.join(map(re.escape, synonym.split()))
        #             line = re.sub(pattern, '', line, flags=re.IGNORECASE).strip()
        #
        # matches = []
        # for color_name in self.COLOR.keys():
        #     if color_name.lower() in line.lower():
        #         matches.append(color_name)
        #
        # if matches:
        #     color = max(matches, key=len)
        #     line = re.sub(re.escape(color), '', line, flags=re.IGNORECASE).strip()

        model_part, price_part = line.rsplit('-', 1)
        price_digits = re.sub(r'\D', '', price_part)
        price_int = int(price_digits)
        model = ' '.join(model_part.split()).strip()
        model, memory = self.extract_memory(model)

        if flags:
            for flag in flags:
                if not memory:
                    memory = None
                yield [model, memory, color, flag, price_int]
        else:
            yield [model, memory, color, flags, price_int]


raw_data_path = '../Raw_Data/LikeMob.txt'
parser = LikeMobParser(raw_data_path)

parser.execute()
