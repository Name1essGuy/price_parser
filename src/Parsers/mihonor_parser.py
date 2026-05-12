from abc import ABC
from base_parser import BaseParser
import re
import variables


class MiHonorParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['🛴', '🎮', '▫']

    # Константы для удаления из строки
    EXCLUDED_LINES = ['^']

    def line_validation(self, line) -> bool:

        if '₽' not in line:
            return False

        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        return True

    def line_cleaner(self, line) -> str:
        result = line
        result = result[:result.index('₽') + 1]
        return result

    def extract_memory(self, model: str) -> tuple[str, str | None]:
        """Извлекает память из модели и возвращает (модель_без_памяти, память)"""
        # Ищем паттерн: цифра/цифра (например, 8/512, 6/128, 12/256)
        memory_match = re.search(r'(\d+\+\d+)(?:TB|GB|Gb)?', model, re.IGNORECASE)

        if memory_match:
            memory = memory_match.group(0)
            model_clean = model.replace(memory, '').strip()
            model_clean = ' '.join(model_clean.split())
            numerator, denominator = memory.split('+')
            # Добавляем суффикс TB к тем моделям, у которых её нет
            if denominator in ('1', '2') and 'TB'.lower() not in denominator.lower():
                memory = f"{memory}TB"
            # Добавляем суффикс Gb к тем моделямЮ у которых её нет
            if len(denominator) > 1 and "TB" not in denominator and "Gb" not in denominator:
                memory = f"{memory}Gb"

            memory = memory.replace('+', '/')

            return model_clean, memory

        # Ищем паттерн: "128, 256, 512, 1TB, 2TB"
        memory_match = re.search(r'\b(128|256|512|1TB|2TB)\b', model)

        if memory_match:
            memory = memory_match.group(1)
            model_clean = model.replace(memory, '').strip()
            model_clean = ' '.join(model_clean.split())

            # Если нет суффикса TB, добавляем Gb
            if 'TB' not in memory:
                memory += 'Gb'

            return model_clean, memory
        return model, None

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

        model_part, price_part = line.rsplit(' ', 1)
        price_int = int(price_part.replace('₽', ''))
        model = ' '.join(model_part.split()).strip()
        model, memory = self.extract_memory(model)

        if flags:
            for flag in flags:
                if not memory:
                    memory = None
                yield [model, memory, color, flag, price_int]
        else:
            yield [model, memory, color, flags, price_int]


raw_data_path = '../Raw_Data/MiHonor.txt'
parser = MiHonorParser(raw_data_path)

parser.execute()