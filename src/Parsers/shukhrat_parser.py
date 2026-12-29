from abc import ABC
from base_parser import BaseParser
import re
import variables


class ShukhratParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['Intel', 'Asus', 'Ray Ban', 'RW', 'Ноутбук']
    SKIP_EMOJIS = ['☄', '🔥', '📱']

    YANDEX_COLORS = {'Бирюзовый': ['Берюзовый', 'Бирюзовая'],
                     'Фиолетовый': ['Фиолетовая'],
                     'Чёрный': ['Черная', 'Чёрная', 'Черный'],
                     'Изумрудный': ['Изумруд'],
                     'Зелёный': ['Зелёная', 'Зеленая'],
                     'Коралловый': ['Коралловая'],
                     'Розовый': ['Розовая'],
                     'Серый': ['Серая'],
                     'Синий': ['Синяя'],
                     'Бежевый': ['Бежевая'],
                     'Желтый': ['Желтая'],
                     'Красный': ['Красная'],
                     'Оранжевый': ['Оранжевая'],
                     'Малиновый': ['Малиновая'],
                     'Антрацит': [],
                     'Песочный': ['Песочная'],
                     'Медный': ['Медная'],
                     'Кобальт': [],
                     'Белый': []
                     }

    CHANGE_COLOR = {'GT30 Pro': {'grey': 'black'},
                    'honor 400': {'grey': 'silver'},
                    'honor 600': {'white': 'gold'},
                    'note 17 pro max': {'white': 'blue'},
                    'note 60 pro': {'grey': 'titanium'}}

    def line_validation(self, line) -> bool:
        if not any(char.isdigit() for char in line):
            return False

        temp = line.lower()
        for flag in self.EMOJI_TO_COUNTRY.keys():
            temp = temp.replace(flag, '')
        temp = temp.replace('gb', '')

        if not any(char.isalpha() for char in temp):
            return False

        if any(emoji in line for emoji in self.SKIP_EMOJIS) or any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False
        return True

    def line_cleaner(self, line) -> str:
        """Очистка строки от мусора"""
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)

        return result

    def extract_price(self, line: str) -> tuple[str, int]:

        redacted_line = line

        match = [int(x) for x in re.findall(r'\d+', line)]
        price = max(match if match else None)
        if price:
            redacted_line = redacted_line.replace(str(price), '')
        return redacted_line, price

    def extract_colors(self, line: str, color_pool: dict) -> tuple[str, tuple[str] | str | None]:
        """Определяет цвет из строки и возвращает (цвет, оставшаяся_строка)"""

        # Список исключений (слова, которые не должны считаться цветами)
        COLOR_EXCEPTIONS = ['redmi', 'blackview']

        normalized_line = line.lower().replace(' ', '')

        if any(trigger.lower() in line.lower() for trigger in ['Яндекс', 'Станция']):
            color_pool = self.YANDEX_COLORS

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

        print(line)
        print(f'        best_color_key = {best_color_key}')
        print(f'        cleaned_line = {cleaned_line}')

        # Меняем цвета для некоторых позиций
        if self.CHANGE_COLOR:
            for key, color_map in self.CHANGE_COLOR.items():
                if key.lower() in cleaned_line.lower():
                    for color in color_map:
                        if color == best_color_key:
                            best_color_key = color_map[color]
                            break

        return cleaned_line, best_color_key


raw_data_path = '../Raw_Data/Шухрат.txt'
parser = ShukhratParser(raw_data_path)

parser.execute()
