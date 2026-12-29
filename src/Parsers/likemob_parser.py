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
    SKIP_PATTERNS = ['SM-', 'штук', 'AirPods Pro 2 USB-C  R', 'AirPods Pro 2 USB-C  L', 'AirPods Pro 2 USB-C Box',
                     'ОТ 5 ШТУК', 'Чехол-клавиатура', 'Book Cover', 'ОТ 10 ШТУК', 'DRP', 'Apple Pods USB C']

    CHANGE_COLOR = {'X7d 8': {'grey': 'silver'},
                    'Мини 3 Про': {'blue': 'Синий',
                                   'black': 'Чёрный'},
                    'Миди': {'black': 'Чёрный'},
                    'Fold 7': {'JetBlack': 'black'},
                    'Flip 7': {'JetBlack': 'black'},
                    'Станция Мини 3': {'Бирюзовый': 'Зелёный'},
                    'Honor 600': {'beige': 'white'},
                    '10 46': {'JetBlack': 'black'},
                    'HONOR 400': {'grey': 'silver'}}

    YANDEX_COLORS = {'Бирюзовый': ['Берюзовый', 'Бирюзовая'],
                     'Фиолетовый': ['Фиолетовая'],
                     'Чёрный': ['Черная', 'Чёрная'],
                     'Изумрудный': ['Изумруд'],
                     'Зелёный': ['Зелёная', 'Зеленая'],
                     'Коралловый': ['Коралловая'],
                     'Розовый': ['Розовая'],
                     'Серый': ['Серая', 'Серебристый'],
                     'Синий': ['Синяя'],
                     'Бежевый': ['Бежевая'],
                     'Желтый': ['Желтая'],
                     'Красный': ['Красная'],
                     'Оранжевый': ['Оранжевая'],
                     'Малиновый': ['Малиновая'],
                     'Антрацит': [],
                     'Песочный': ['Песочная'],
                     'Медный': ['Медная'],
                     'Кобальт': []
                     }

    def line_validation(self, line) -> bool:
        if '-' not in line.replace('LikeMob Опт-П53', ''):
            return False
        if any(skip_pattern in line for skip_pattern in self.SKIP_PATTERNS):
            return False
        return True

    def line_cleaner(self, line) -> str:
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)

        return result

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Выделяет цену из строки и возвращает очищенную строку и цену.

        Args:
            line: Строка вида "🇷🇺Note 15  6/128 Purple-11800"

        Returns:
            Кортеж (очищенная_строка, цена)
        """
        # Находим позицию последнего дефиса (разделитель перед ценой)
        dash_pos = line.rfind('-')

        if dash_pos == -1:
            # Если дефис не найден, возвращаем исходную строку и 0
            return line, 0

        # Извлекаем цену после дефиса
        price_str = line[dash_pos + 1:].strip()

        # Преобразуем в число
        price = int(price_str) if price_str.isdigit() else 0

        # Очищаем строку: удаляем дефис и цену
        cleaned_line = line[:dash_pos].strip()

        return cleaned_line, price

    def extract_colors(self, line: str, color_pool: dict) -> tuple[str, tuple[str] | str | None]:
        """Определяет цвет из строки и возвращает (цвет, оставшаяся_строка)"""

        # Список исключений (слова, которые не должны считаться цветами)
        COLOR_EXCEPTIONS = ['redmi', 'blackview']

        normalized_line = line.lower().replace(' ', '')

        color_pool_likemob = color_pool.copy()

        if 'Станция'.lower() in line.lower() \
                or 'Стрит'.lower() in line.lower() \
                or 'Лайт 2'.lower() in line.lower() \
                or 'Макс'.lower() in line.lower() \
                or 'Zigbee'.lower() in line.lower():
            color_pool_likemob = self.YANDEX_COLORS

        candidates = []
        for color_key, synonyms in color_pool_likemob.items():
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


raw_data_path = '../Raw_Data/LikeMob.txt'
parser = LikeMobParser(raw_data_path)

parser.execute()
