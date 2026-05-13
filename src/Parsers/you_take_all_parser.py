from abc import ABC
from base_parser import BaseParser
import variables


class YouTakeAllParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['Roborock', 'Dreame', 'Vivo', 'Vacuum', 'Power Adapter', 'Intel Core', 'мятая коробка']

    # Константы для удаления из строки
    EXCLUDED_EMOJIS = ['•']
    EXCLUDED_SUBSTRINGS = ['От 1 шт - ', 'SM-L705F']

    def line_validation(self, line) -> bool:
        if line == '':
            return False
        if '•' not in line and 'От 1 шт' not in line:
            return False
        if 'slim' in line.lower() \
                and not any(item in line.lower() for item in ['spark slim', 'note 14 pro']):
            return False
        return True

    def line_cleaner(self, line) -> str:
        clean_line = line
        if '•' in line:
            for region in self.EMOJI_TO_COUNTRY.keys():
                clean_line = clean_line.replace(region, '').strip()
            for emoji in self.EXCLUDED_EMOJIS:
                clean_line = clean_line.replace(emoji, '').strip()
            for substring in self.EXCLUDED_SUBSTRINGS:
                clean_line = clean_line.replace(substring, '').strip()
        else:
            for substring in self.EXCLUDED_SUBSTRINGS:
                clean_line = clean_line.replace(substring, '').strip()
            clean_line = clean_line.replace(' ', '')
        return clean_line

    def line_parser(self, line):
        pass

    def parse(self) -> list[list[str | int]]:
        self.parsed_data = []
        skip_flag = False
        for item in self.raw_data:
            if self.line_validation(item):
                print(f"Обрабатываем: {item}")
                if '•' in item:
                    if any(pattern in item for pattern in self.SKIP_PATTERNS):
                        skip_flag = True
                    else:
                        skip_flag = False
                    if not skip_flag:
                        current_model = self.line_cleaner(item)
                        redacted_model, color = self.determine_color(current_model, variables.COLORS)
                        model, memory = self.extract_memory(redacted_model)
                        # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                        self.parsed_data.append([item])
                        # ==========================
                elif not skip_flag:
                    redacted_line = self.line_cleaner(item)
                    redacted_line, region = self.determine_regions(redacted_line, self.EMOJI_TO_COUNTRY)
                    price = int(redacted_line)
                    manufacturer, model = self.standardize_model_name(model, memory)
                    # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                    self.parsed_data.append([item])
                    # ==========================
                    self.parsed_data.append(self.csv_list_crafter(manufacturer, model, memory, color, region[0], price))
                    # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                    self.parsed_data.append([])
                    # ==========================
        return self.parsed_data
        pass


raw_data_path = '../Raw_Data/YouTakeAll.txt'
parser = YouTakeAllParser(raw_data_path)

parser.execute()
