from abc import ABC
from typing import Dict
from base_parser import BaseParser
import re
import variables


class MitinoParser(BaseParser, ABC):
    """Парсер прайса от поставщика Митино"""

    headline_manufacturer = None
    headline_manufacturer_pattern = r'\*([^*]+)\*'

    # Константы для маппинга эмодзи в цвета
    EMOJI_TO_COLOR = {
        '⚙/🟠': 'grey',
        '⚫': 'black',
        '⚪': 'white',
        '💖': 'pink',
        '🟢': 'green',
        '🩵': 'blue',
        '🔵': 'blue',
        '❄': 'blue',
        '⚙': 'grey',
        '🟣': 'violet',
        '🟡': 'gold',
        '⭐': 'gold',
        '🟠': 'orange',
        '❤': 'red',
        '🔴': 'red',
        '🟤': 'brown',
        '\U0001fa76': 'grey',
        '🤎': 'brown',
        '💚': 'green',
        'Black Milanese Loop': 'Black Milanese Loop',
        'Black Ti Green': 'Black Ti Green',
        'Black Ocean Band': 'Black Ocean Band',
        'Natural Milanese Loop': 'Natural Milanese Loop',
        'Black Ti Black': 'Black Ti Black'
    }

    # Константы для поиска цвета
    COLOR_EMOJIS = ['⚙/🟠', '⚫', '⚪', '💖', '🟢', '🩵', '🔵', '⚙', '🟣', '🟡', '⭐', '🟠', '❤', '🟤', '🩶️', '🤎', '💚', '❄',
                    '👗', '🔴']

    # Константы для замены цветов

    NAVY_MODELS = ['A35 ', 'A55 ', 'A57 ', 'M15 ', 'S21 FE ', 'S25 ', 'Z Fold 6 ', 'Z Flip 6 ', 'Tab A9 ']
    SILVER_MODELS = ['S25 1', 'Z Fold 7 1', 'M8 Pro 1', 'X7 1', 'Buds 3 Pro', 'Xiaomi Watch S5', 'Fit 3', 'Watch 8 40']
    WHITE_SILVER_MODELS = ['S25 Ultra 1']
    SILVER_BLUE_MODELS = ['S25 Ultra 1']
    ORANGE_MODELS = ['15C 4/128']
    GREY_MODELS = ['Watch 8', 'Pad X8B', 'Mate Pad ', 'Pad 8', 'Pad M1 ', 'Pad X1 ']
    YELLOW_MODELS = ['14 ', 'X7 Pro']
    TEAL_MODELS = ['16 ']
    BEIGE_MODELS = ['Realme 16 Pro']

    YANDEX_COLORS = {'👗': 'Зелёный',
                     '⚫': 'Чёрный',
                     '🟣': 'Фиолетовый',
                     '🟠': 'Оранжевый',
                     '🟢': 'Зелёный',
                     '🔵': 'Синий',
                     '⚙': 'Серый',
                     '💖': 'Малиновый',
                     '⚪': 'Бежевый',
                     '🔴': 'Красный'
                     }

    WATCH_8_COLORS = {'⚙/🟠': 'grey',
                      '🔵': 'blue',
                      '⚫': 'silver'}

    IPHONE_MODELS = ['14 ', '15 ', '16 ', '17 ', '17e ']
    IPHONE_COLORS = {'🟡': 'yellow',
                     '🔴': 'red',
                     '⚫': 'black',
                     '🔵': 'blue',
                     '💖': 'pink',
                     '🟠': 'Desert',
                     '⚪': 'white',
                     '🟣': 'violet',
                     '🟢': 'Sage',
                     '⚙': 'Natural',
                     }
    IPHONE_17PRO_COLORS = {'⚪': 'silver',
                           '🟠': 'orange'
                           }
    APPLE_WATCH_MODELS = ['S11 ']
    APPLE_WATCH_COLORS = {'⚫': 'black',
                          '⚙': 'grey',
                          '⚪': 'silver',
                          '💖': 'RoseGold'}
    LIGHTGRAY_MODELS = ['A56 ']
    LIGHTGRAY_COLORS = {'⚙': 'LightGray',
                        '⚫': 'grey'}

    REDMI_PAD_2_COLORS = {'⚫': 'grey'}


    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для пропуска позиций
    SKIP_TRIGGER_EMOJIS = ['🌀', '🔌', '💻', '🖱', '🖊️', '⚡', '💫', '💯', '⌨', '🏠', '📷', '☘', '🔨', '💦', '🔆']
    SKIP_PATTERNS = ['MHFD4', 'MHFH4', '2Sim', 'Dual Sim', 'eSim', 'Sim+eSim', 'AUX', 'книга', 'царапинка', 'СЗУ',
                     'MacBook', 'Dyson', 'Asus', 'Мощность', 'PS5', 'DJI', 'GARMIN', 'Oscal', 'Unihertz', 'Nubia',
                     'BV ', 'JBL', 'Sony', 'Marshall', 'AKG', 'RedMagic', 'Pencil', 'Дефект', 'VK', 'Sber', 'HT01',
                     'Очиститель', 'GoPro', 'Dreame', 'Sinnheiser', 'предактив', '(1:1)', 'M4/16/512', 'MDH74⚪',
                     'Диктофон', 'HS09 Ceramic Apricot', 'Power Bank', 'MHFC', 'MDH', 'Фитнес-браслет', 'HS0',
                     'обменка', 'царапка', 'MHFJ4', 'MDVQ4', 'EarPods', '1:1', 'MDV94', 'Монитор', 'Lenovo',
                     'Sennheiser', '12-ступенчатая', 'Bowers', 'Акб', 'MHFA4', 'Vacuum Cleaner', 'коцка', 'Обменки']

    # Константы для удаления из строки
    EXCLUDED_EMOJIS = ['💎', '⌚', '👍', '🎧', '❗', '️', '🆕', '🔥', '🚀', '🍋', '🍎', '🖤', '📹', '🎼', '♻']
    EXCLUDED_WORDS = ['Планшет', 'Игровой планшет', 'дисплей', 'PaperMatte', 's/m', 'm/l']

    def line_validation(self, line):

        # Определение блока производителя
        if re.search(self.headline_manufacturer_pattern, line):
            self.determine_headline_manufacturer(line)
            return False

        if any(trigger in line for trigger in ['–––', '🇺🇸']):
            return False

        if any(emoji in line for emoji in self.SKIP_TRIGGER_EMOJIS) or \
                any(pattern.lower() in line.lower() for pattern in self.SKIP_PATTERNS) or \
                ('-' not in line) or \
                ('—' in line):
            return False

        if '🇯🇵' in line and 'air' not in line.lower():
            return False

        return True

    def determine_headline_manufacturer(self, line):
        match = re.search(self.headline_manufacturer_pattern, line)
        result = match.group(1)
        self.headline_manufacturer = result

    def standardize_model_name(self, model, memory) -> tuple[str, str]:
        manufacturer_mapping = variables.MANUFACTURER_MAPPING
        manufacturer = None
        standardized_model = None
        estimated_manufacturers = None

        for key in manufacturer_mapping.keys():
            if key.lower() in model.lower():
                manufacturer = key
                standardized_model = self.format_model_name(manufacturer, (re.sub(re.escape(manufacturer), '', model,
                                                                                  flags=re.IGNORECASE).strip()),
                                                            manufacturer_mapping)
        if not manufacturer:
            estimated_manufacturers = self.mapping_value_search(model, manufacturer_mapping)
            if estimated_manufacturers:
                manufacturer = self.determine_manufacturer(estimated_manufacturers, model, memory)
                standardized_model = self.format_model_name(manufacturer, model, manufacturer_mapping)

        return manufacturer if manufacturer else 'Unknown_manufacturer', standardized_model if standardized_model else f'Unknown_model_name:({model})'

    def determine_manufacturer(self, manufacturers: dict, model: str, memory: str):
        manufacturer = None
        standardized_model_name = ''
        print(f' memory = {memory}')
        print(f' manufacturers = {manufacturers}')
        if 'Apple' in manufacturers:
            if memory and '/' not in memory:
                for element in sorted(manufacturers['Apple'], key=len, reverse=True):
                    if element.lower().replace(' ', '') in model.lower().replace(' ', ''):
                        manufacturer = 'Apple'
                        # standardized_model_name = element
            elif not memory:
                for element in sorted(manufacturers['Apple'], key=len, reverse=True):
                    if element.lower().replace(' ', '') in model.lower().replace(' ', ''):
                        manufacturer = 'Apple'
            else:
                # Удаляем Apple во всех остальных случаях
                manufacturers.pop('Apple')

        for manufacturer_name, model_list in manufacturers.items():
            for model_name in model_list:
                if len(model_name) > len(standardized_model_name):
                    manufacturer = manufacturer_name
                    standardized_model_name = model_name

        return manufacturer

    def line_cleaner(self, line):
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)

        for emoji in self.EXCLUDED_EMOJIS:
            result = result.replace(emoji, '')
        for word in self.EXCLUDED_WORDS:
            result = result.replace(word, '')
        return result.strip()

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Извлекает цену из строки с товаром.
        Цена находится после последнего дефиса '-'.
        Возвращает (строка_без_цены_и_дефиса, цена)
        """

        # Ищем паттерн: дефис, возможно пробел, затем цифры
        # Ищем последнее вхождение в строке (не обязательно в конце)
        matches = list(re.finditer(r'-\s*(\d+)', line))
        if not matches:
            raise ValueError(f"Не удалось найти цену в строке: {line}")

        # Берем последнее найденное совпадение
        last_match = matches[-1]
        price = int(last_match.group(1))

        # Удаляем найденный паттерн из строки
        start_pos = last_match.start()
        end_pos = last_match.end()

        # Обрезаем строку, удаляя найденную цену
        model_part = line[:start_pos].strip() + line[end_pos:].strip()

        # Очищаем модель от лишних пробелов
        model_part = re.sub(r'\s+', ' ', model_part).strip()

        return model_part, price

    def extract_colors(self, line: str, color_pool: dict) -> tuple[str, list[str]]:
        """Определяет все цвета из строки и возвращает (строка_без_цветов, список_цветов)"""

        # Список исключений (слова, которые не должны считаться цветами)
        COLOR_EXCEPTIONS = ['redmi']

        original_line = line
        found_colors = []
        cleaned_line = line

        color_pool_mitino = self.EMOJI_TO_COLOR.copy()

        if 'Станция'.lower() in line.lower():
            color_pool_mitino = self.YANDEX_COLORS

        if any(line.lower().startswith(item.lower()) for item in self.IPHONE_MODELS):
            color_pool_mitino = self.IPHONE_COLORS
            if line.lower().startswith('17 pro'):
                color_pool_mitino.update(self.IPHONE_17PRO_COLORS)

        if any(line.lower().startswith(item.lower()) for item in self.APPLE_WATCH_MODELS):
            color_pool_mitino = self.APPLE_WATCH_COLORS

        if any(line.lower().startswith(item.lower()) for item in self.LIGHTGRAY_MODELS):
            color_pool_mitino.update(self.LIGHTGRAY_COLORS)

        if 'redmipad2' in line.lower().replace(' ', ''):
            color_pool_mitino.update(self.LIGHTGRAY_COLORS)

        # 0. Сначала проверяем составные цвета из EMOJI_TO_COLOR
        # Сортируем по длине (сначала самые длинные)
        compound_colors = []
        for key, value in color_pool_mitino.items():
            # Проверяем, что это составное слово (содержит пробел или длиннее 2 символов)
            # и не является эмодзи
            if (' ' in key or len(key) > 2) and key not in self.COLOR_EMOJIS:
                compound_colors.append((len(key), key, value))

        compound_colors.sort(key=lambda x: x[0], reverse=True)

        # Ищем составные цвета в строке
        for length, compound_color, color_value in compound_colors:
            # Ищем точное совпадение с учетом регистра
            pattern = r'(?<!\w)' + re.escape(compound_color) + r'(?!\w)'
            matches = list(re.finditer(pattern, cleaned_line, re.IGNORECASE))

            if matches:
                # Если нашли составной цвет, удаляем его и возвращаем результат
                for match in matches:
                    found_colors.append(color_value)
                    # Удаляем найденное вхождение
                    cleaned_line = cleaned_line[:match.start()] + cleaned_line[match.end():]

                # Очищаем строку от лишних пробелов
                cleaned_line = re.sub(r'\s+', ' ', cleaned_line).strip()

                # Возвращаем результат без дальнейшего поиска
                return cleaned_line, found_colors

        # 1. Сначала ищем и удаляем все эмодзи-цвета
        for emoji in self.COLOR_EMOJIS:
            while emoji in cleaned_line:
                # Находим позицию эмодзи
                emoji_pos = cleaned_line.find(emoji)
                if emoji_pos != -1:
                    color_key = color_pool_mitino.get(emoji, emoji)
                    found_colors.append(color_key)
                    # Удаляем эмодзи из строки
                    cleaned_line = cleaned_line[:emoji_pos] + cleaned_line[emoji_pos + len(emoji):]

        # 2. Теперь ищем текстовые цвета в оставшейся строке
        # Сортируем кандидатов по длине (сначала самые длинные)
        candidates = []
        for color_key, synonyms in color_pool_mitino.items():
            # Добавляем сам ключ
            norm_key = color_key.lower().replace(' ', '')
            if norm_key:
                candidates.append((len(norm_key), norm_key, color_key, color_key))

            # Добавляем синонимы
            for synonym in synonyms:
                norm_syn = synonym.lower().replace(' ', '')
                if norm_syn:
                    candidates.append((len(norm_syn), norm_syn, synonym, color_key))

        # Сортируем по убыванию длины
        candidates.sort(key=lambda x: x[0], reverse=True)

        # Собираем все найденные текстовые цвета
        temp_line = cleaned_line
        text_colors_found = []

        for length, norm_candidate, original_candidate, color_key in candidates:
            # Проверяем исключения
            if color_key.lower() == 'red':
                # Проверяем, не является ли это частью "redmi"
                if 'redmi' in temp_line.lower():
                    # Проверяем контекст каждого вхождения
                    matches = list(re.finditer(re.escape(original_candidate), temp_line, re.IGNORECASE))
                    for match in matches:
                        context_start = max(0, match.start() - 5)
                        context_end = min(len(temp_line), match.end() + 5)
                        context = temp_line[context_start:context_end].lower()
                        if 'redmi' in context:
                            continue  # Пропускаем это вхождение
                        # Если не redmi, обрабатываем
                        found_colors.append(color_key)
                        temp_line = temp_line[:match.start()] + temp_line[match.end():]
                        break
                else:
                    # Ищем все вхождения
                    pattern = r'(?<!\w)' + re.escape(original_candidate) + r'(?!\w)'
                    matches = list(re.finditer(pattern, temp_line, re.IGNORECASE))
                    if matches:
                        for match in matches:
                            found_colors.append(color_key)
                        # Удаляем все найденные вхождения
                        for match in reversed(matches):
                            temp_line = temp_line[:match.start()] + temp_line[match.end():]
            else:
                # Ищем все вхождения
                pattern = r'(?<!\w)' + re.escape(original_candidate) + r'(?!\w)'
                matches = list(re.finditer(pattern, temp_line, re.IGNORECASE))
                if matches:
                    for match in matches:
                        found_colors.append(color_key)
                    # Удаляем все найденные вхождения
                    for match in reversed(matches):
                        temp_line = temp_line[:match.start()] + temp_line[match.end():]

        # Очищаем строку от лишних пробелов
        cleaned_line = re.sub(r'\s+', ' ', temp_line).strip()

        # Удаляем дубликаты цветов, сохраняя порядок
        seen = set()
        unique_colors = []
        for color in found_colors:
            if color not in seen:
                seen.add(color)
                unique_colors.append(color)

        # Замена blue на navy у некоторых моделей
        if any(item.lower() in cleaned_line.lower() for item in self.NAVY_MODELS)\
                and '🔵' in line:
            if '❄' in line:
                unique_colors.append('navy')
            else:
                index = unique_colors.index('blue')
                unique_colors[index] = 'navy'

        # Замена на silver у некоторых моделей
        if any(item.lower() in cleaned_line.lower() for item in self.SILVER_MODELS):
            if '⚪' in line:
                index = unique_colors.index('white')
                unique_colors[index] = 'silver'
            if '⚙' in line:
                if 'grey' in unique_colors:
                    index = unique_colors.index('grey')
                    unique_colors[index] = 'silver'
            if '⚫' in line and self.SILVER_MODELS[7].lower() in cleaned_line.lower():
                if 'black' in unique_colors:
                    index = unique_colors.index('black')
                    unique_colors[index] = 'silver'

        # Замена на WhiteSilver у некоторых моделей
        if any(item.lower() in cleaned_line.lower() for item in self.WHITE_SILVER_MODELS) \
                and any(emoji in line for emoji in ['⚪']):
            if 'white' in unique_colors:
                index = unique_colors.index('white')
                unique_colors[index] = 'WhiteSilver'

        # Замена на BlueSilver у некоторых моделей
        if any(item.lower() in cleaned_line.lower() for item in self.SILVER_BLUE_MODELS):
            if any(emoji in line for emoji in ['🩵', '❄']):
                index = unique_colors.index('blue')
                unique_colors[index] = 'SilverBlue'

        # Замена на orange у некоторых моделей
        if any(item.lower() in cleaned_line.lower() for item in self.ORANGE_MODELS) and any(
                emoji in line for emoji in ['🟡']):
            index = unique_colors.index('gold')
            unique_colors[index] = 'orange'

        # Замена на grey у некоторых моделей
        if any(item.lower() in cleaned_line.lower() for item in self.GREY_MODELS):
            if any(emoji in line for emoji in ['⚫']):
                if 'black' in unique_colors:
                    index = unique_colors.index('black')
                    if 'Watch 8 Ultra'.lower() in line.lower():
                        unique_colors[index] = 'silver'
                    else:
                        unique_colors[index] = 'grey'

        if any(cleaned_line.startswith(item) for item in self.TEAL_MODELS):
            if '🟢' in line:
                index = unique_colors.index('Sage')
                unique_colors[index] = 'Teal'

        if any(item.lower() in cleaned_line.lower() for item in self.YELLOW_MODELS):
            if '🟡' in line:
                if 'gold' in unique_colors:
                    index = unique_colors.index('gold')
                    unique_colors[index] = 'yellow'

        if any(item.lower() in cleaned_line.lower() for item in self.BEIGE_MODELS):
            if '🟡' in line:
                if 'gold' in unique_colors:
                    index = unique_colors.index('gold')
                    unique_colors[index] = 'beige'

        if 'fold8ultra' in cleaned_line.lower().replace(' ', ''):
            if '⚫' in line:
                if 'black' in unique_colors:
                    index = unique_colors.index('black')
                    unique_colors[index] = 'cream'
            if '⚪' in line:
                if 'white' in unique_colors:
                    index = unique_colors.index('white')
                    unique_colors[index] = 'cream'

        if '90s Pro Max' in cleaned_line.lower().replace(' ', ''):
            if '⚫' in line:
                if 'black' in unique_colors:
                    index = unique_colors.index('black')
                    unique_colors[index] = 'grey'



        # Чуть-чуть замена названия для яндекс станций
        if cleaned_line in 'Яндекс Станция Мини 3':
            cleaned_line = 'Яндекс Станция Мини 3 С Часами'

        return cleaned_line, unique_colors


raw_data_path = '../Raw_Data/Митино.txt'
parser = MitinoParser(raw_data_path)

parser.execute()
