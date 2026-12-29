from abc import ABC
from typing import Dict
from base_parser import BaseParser
import re
import variables


class MitinoParser(BaseParser, ABC):
    """Парсер прайса от поставщика Митино"""

    headline_manufacturer = None
    headline_manufacturer_pattern = r'\*([^*]+)\*'

    # ---------- Цвета ----------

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
        'Black Ti Black': 'Black Ti Black',
    }

    # Эмодзи-цвета: базовые + варианты с U+FE0F
    COLOR_EMOJIS = [
        # составные / длинные — первыми
        '⚙/🟠',
        # базовые без U+FE0F
        '⚫', '⚪', '💖', '🟢', '🩵', '🔵', '⚙', '🟣', '🟡', '⭐',
        '🟠', '❤', '🟤', '🩶', '🤎', '💚', '❄', '👗', '🔴',
        # те же с U+FE0F
        '⚫\ufe0f', '⚪\ufe0f', '💖\ufe0f', '🟢\ufe0f', '🩵\ufe0f',
        '🔵\ufe0f', '⚙\ufe0f', '🟣\ufe0f', '🟡\ufe0f', '⭐\ufe0f',
        '🟠\ufe0f', '❤\ufe0f', '🟤\ufe0f', '🩶\ufe0f', '🤎\ufe0f',
        '💚\ufe0f', '❄\ufe0f', '🔴\ufe0f',
    ]

    # ---------- Замены цветов для отдельных моделей ----------

    YANDEX_COLORS = {
        '👗': 'Зелёный',
        '⚫': 'Чёрный',
        '🟣': 'Фиолетовый',
        '🟠': 'Оранжевый',
        '🟢': 'Зелёный',
        '🔵': 'Синий',
        '⚙': 'Серый',
        '💖': 'Малиновый',
        '⚪': 'Бежевый',
        '🔴': 'Красный',
    }

    IPHONE_MODELS = ['14 ', '15 ', '16 ', '17 ', '17e ']
    IPHONE_COLORS = {
        '🟡': 'yellow',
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
    IPHONE_17PRO_COLORS = {'⚪': 'silver', '🟠': 'orange'}

    APPLE_WATCH_MODELS = ['S11 ']
    APPLE_WATCH_COLORS = {'⚫': 'black', '⚙': 'grey', '⚪': 'silver', '💖': 'RoseGold'}
    LIGHTGRAY_MODELS = ['A56 ']
    LIGHTGRAY_COLORS = {'⚙': 'LightGray', '⚫': 'grey'}
    REDMI_PAD_2_COLORS = {'⚫': 'grey'}

    # ---------- Страны, пропуски, мусор ----------

    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    SKIP_TRIGGER_EMOJIS = ['🌀', '🔌', '💻', '🖱', '🖊️', '⚡', '💫', '💯', '⌨', '🏠', '📷', '☘', '🔨', '💦', '🔆']
    SKIP_PATTERNS = [
        'MHFD4', 'MHFH4', '2Sim', 'Dual Sim', 'eSim', 'Sim+eSim', 'AUX', 'книга', 'царапинка', 'СЗУ',
        'MacBook', 'Dyson', 'Asus', 'Мощность', 'PS5', 'DJI', 'GARMIN', 'Oscal', 'Unihertz', 'Nubia',
        'BV ', 'JBL', 'Sony', 'Marshall', 'AKG', 'RedMagic', 'Pencil', 'Дефект', 'VK', 'Sber', 'HT01',
        'Очиститель', 'GoPro', 'Dreame', 'Sinnheiser', 'предактив', '(1:1)', 'M4/16/512', 'MDH74⚪',
        'Диктофон', 'HS09 Ceramic Apricot', 'Power Bank', 'MHFC', 'MDH', 'Фитнес-браслет', 'HS0',
        'обменка', 'царапка', 'MHFJ4', 'MDVQ4', 'EarPods', '1:1', 'MDV94', 'Монитор', 'Lenovo',
        'Sennheiser', '12-ступенчатая', 'Bowers', 'Акб', 'MHFA4', 'Vacuum Cleaner', 'коцка',
    ]

    EXCLUDED_EMOJIS = ['💎', '⌚', '👍', '🎧', '❗', '️', '🆕', '🔥', '🚀', '🍋', '🍎', '🖤', '📹', '🎼', '♻']
    EXCLUDED_WORDS = ['Планшет', 'Игровой планшет', 'дисплей', 'PaperMatte', 's/m', 'm/l']

    CHANGE_COLOR = {'Watch 8': {'white': 'silver',
                                'black': 'grey'},
                    'Watch 9': {'white': 'cream',
                                'black': 'grey'}
                    }

    # ---------- Валидация ----------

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
        self.headline_manufacturer = match.group(1)

    # ---------- Очистка / извлечение ----------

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
        matches = list(re.finditer(r'-\s*(\d+)', line))
        if not matches:
            raise ValueError(f"Не удалось найти цену в строке: {line}")

        last_match = matches[-1]
        price = int(last_match.group(1))

        start_pos = last_match.start()
        end_pos = last_match.end()

        model_part = line[:start_pos].strip() + line[end_pos:].strip()
        model_part = re.sub(r'\s+', ' ', model_part).strip()

        return model_part, price

    # ---------- Разбивка по цветам ----------

    def split_by_colors(self, line: str):
        """
        Разбивает строку на N строк — по одной на каждый эмодзи-цвет,
        СОХРАНЯЯ эмодзи в каждой строке. Цена остаётся в каждой части.

        Пример:
            '🇷🇺A07 4/128⚫️🟢🟣-11800'
                -> '🇷🇺A07 4/128⚫️-11800'
                -> '🇷🇺A07 4/128🟢-11800'
                -> '🇷🇺A07 4/128🟣-11800'
        """
        color_emojis = sorted(self.COLOR_EMOJIS, key=len, reverse=True)

        found = []
        i = 0
        n = len(line)
        while i < n:
            for e in color_emojis:
                if line.startswith(e, i):
                    found.append((i, i + len(e), e))
                    i += len(e)
                    break
            else:
                i += 1

        if not found:
            yield line
            return

        # Базовая строка без эмодзи-цветов
        base_parts = []
        prev_end = 0
        for start, end, _ in found:
            base_parts.append(line[prev_end:start])
            prev_end = end
        base_parts.append(line[prev_end:])
        base = ''.join(base_parts)

        # Для каждого эмодзи — вставляем его перед ценой
        for _, _, emoji in found:
            price_match = re.search(r'(\s*-\s*\d+.*)$', base)
            if price_match:
                head = base[:price_match.start()].rstrip()
                tail = base[price_match.start():]
                yield f'{head}{emoji}{tail}'
            else:
                yield f'{base.rstrip()}{emoji}'

    # ---------- Экстракция цветов ----------

    def extract_colors(self, line: str, color_pool: dict) -> tuple[str, list[str]]:
        """Определяет все цвета из строки и возвращает (строка_без_цветов, список_цветов)"""

        COLOR_EXCEPTIONS = ['redmi']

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

        # 0. Составные цвета из EMOJI_TO_COLOR
        compound_colors = []
        for key, value in color_pool_mitino.items():
            if (' ' in key or len(key) > 2) and key not in self.COLOR_EMOJIS:
                compound_colors.append((len(key), key, value))

        compound_colors.sort(key=lambda x: x[0], reverse=True)

        for length, compound_color, color_value in compound_colors:
            pattern = r'(?<!\w)' + re.escape(compound_color) + r'(?!\w)'
            matches = list(re.finditer(pattern, cleaned_line, re.IGNORECASE))

            if matches:
                for match in matches:
                    found_colors.append(color_value)
                    cleaned_line = cleaned_line[:match.start()] + cleaned_line[match.end():]

                cleaned_line = re.sub(r'\s+', ' ', cleaned_line).strip()
                return cleaned_line, found_colors

        # 1. Эмодзи-цвета
        for emoji in self.COLOR_EMOJIS:
            while emoji in cleaned_line:
                emoji_pos = cleaned_line.find(emoji)
                if emoji_pos != -1:
                    color_key = color_pool_mitino.get(emoji, emoji)
                    found_colors.append(color_key)
                    cleaned_line = cleaned_line[:emoji_pos] + cleaned_line[emoji_pos + len(emoji):]

        # 2. Текстовые цвета
        candidates = []
        for color_key, synonyms in color_pool_mitino.items():
            norm_key = color_key.lower().replace(' ', '')
            if norm_key:
                candidates.append((len(norm_key), norm_key, color_key, color_key))

            for synonym in synonyms:
                norm_syn = synonym.lower().replace(' ', '')
                if norm_syn:
                    candidates.append((len(norm_syn), norm_syn, synonym, color_key))

        candidates.sort(key=lambda x: x[0], reverse=True)

        temp_line = cleaned_line

        for length, norm_candidate, original_candidate, color_key in candidates:
            if color_key.lower() == 'red':
                if 'redmi' in temp_line.lower():
                    matches = list(re.finditer(re.escape(original_candidate), temp_line, re.IGNORECASE))
                    for match in matches:
                        context_start = max(0, match.start() - 5)
                        context_end = min(len(temp_line), match.end() + 5)
                        context = temp_line[context_start:context_end].lower()
                        if 'redmi' in context:
                            continue
                        found_colors.append(color_key)
                        temp_line = temp_line[:match.start()] + temp_line[match.end():]
                        break
                else:
                    pattern = r'(?<!\w)' + re.escape(original_candidate) + r'(?!\w)'
                    matches = list(re.finditer(pattern, temp_line, re.IGNORECASE))
                    if matches:
                        for match in matches:
                            found_colors.append(color_key)
                        for match in reversed(matches):
                            temp_line = temp_line[:match.start()] + temp_line[match.end():]
            else:
                pattern = r'(?<!\w)' + re.escape(original_candidate) + r'(?!\w)'
                matches = list(re.finditer(pattern, temp_line, re.IGNORECASE))
                if matches:
                    for match in matches:
                        found_colors.append(color_key)
                    for match in reversed(matches):
                        temp_line = temp_line[:match.start()] + temp_line[match.end():]

        cleaned_line = re.sub(r'\s+', ' ', temp_line).strip()

        # Уникальные цвета
        seen = set()
        unique_colors = []
        for color in found_colors:
            if color not in seen:
                seen.add(color)
                unique_colors.append(color)

        return cleaned_line, unique_colors

    # ---------- Парсинг ----------

    def parse(self) -> Dict:
        self.parsed_data = {}
        new_positions_json_data = {}

        for item in self.raw_data:
            item = item.replace('—', '–')

            if not self.line_validation(item):
                continue

            # Разбиваем строку на N строк — по одной на каждый цвет
            for item_single_color in self.split_by_colors(item):

                clean_item = self.line_cleaner(item_single_color)
                raw_string, item_price = self.extract_price(clean_item)
                raw_item_name, item_regions = self.extract_regions(
                    raw_string, self.EMOJI_TO_COUNTRY
                )
                is_approved = self.check_approved_position(raw_item_name)

                # Совпадение с одобренной позицией
                if is_approved:
                    for approved_item_name in is_approved['parsed_name']:
                        if approved_item_name not in self.parsed_data:
                            self.parsed_data[approved_item_name] = {"content": {}}

                        content = self.parsed_data[approved_item_name]["content"]

                        if item_regions:
                            for region in item_regions:
                                if region not in content or item_price < content[region]:
                                    content[region] = item_price
                        else:
                            if None not in content or item_price < content[None]:
                                content[None] = item_price

                # Позиция не найдена в одобренных
                else:
                    for model, memory, color, region, price in self.line_parser(
                            raw_item_name, item_regions, item_price):
                        manufacturer, model = self.standardize_model_name(model, memory)
                        parsed_item_name, parsed_item_region, parsed_item_price = \
                            self.data_crafter(manufacturer, model, memory, color, region, price)

                        if parsed_item_name not in self.parsed_data:
                            self.parsed_data[parsed_item_name] = {"content": {}}

                        content = self.parsed_data[parsed_item_name]["content"]

                        if parsed_item_region not in content or parsed_item_price < content[parsed_item_region]:
                            content[parsed_item_region] = parsed_item_price

                        if raw_item_name not in new_positions_json_data:
                            new_positions_json_data[raw_item_name] = {
                                "parsed_name": [parsed_item_name]
                            }
                        elif parsed_item_name not in new_positions_json_data[raw_item_name]["parsed_name"]:
                            new_positions_json_data[raw_item_name]["parsed_name"].append(
                                parsed_item_name
                            )

        if new_positions_json_data:
            self.save_to_json(
                new_positions_json_data,
                f'{self.new_positions_json_dir}/{self.file_path.stem}_dictionary'
            )
        return self.parsed_data

raw_data_path = '../Raw_Data/Митино.txt'
parser = MitinoParser(raw_data_path)

parser.execute()