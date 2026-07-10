from abc import ABC
from base_parser import BaseParser
import re
import variables
from typing import Dict


class SherzodParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['OPPO', 'UMIDIGI', '🔋', 'ASUS', 'Ryzen', 'Ruzen', 'MSI', 'Processor', 'RTX-3050', 'Marshall',
                     'Intel Core', 'MagicBook X14', '₽', 'Slim']
    SKIP_POSITIONS = ['HUAWEI MatePad Pro 12.2 WiFi🇷🇺12/512']

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Извлекает цену из строки с товаром.
        """
        # Находим все числа в строке
        numbers = re.findall(r'\d+', line)
        if not numbers:
            raise ValueError(f"Не удалось найти числа в строке: {line}")

        # Преобразуем в int и находим самое большое (это и есть цена)
        numbers_int = [int(n) for n in numbers]
        price = max(numbers_int)

        # Находим исходное строковое представление цены
        price_str = str(price)

        # Удаляем цену из строки (с учётом возможных пробелов вокруг)
        line_without_price = re.sub(rf'\s*{re.escape(price_str)}\s*', ' ', line).strip()
        # Убираем лишние пробелы
        line_without_price = re.sub(r'\s+', ' ', line_without_price)

        return (line_without_price, price)

    def line_validation(self, line) -> bool:
        if any(line == skip_position for skip_position in self.SKIP_POSITIONS):
            return False

        if not any(char.isdigit() for char in line):
            return False

        if any(pattern in line for pattern in self.SKIP_PATTERNS):
            return False

        pattern = r'ОТ \d*ШТ'
        if re.search(pattern, line):
            return False
        return True

    def line_cleaner(self, line) -> str:
        """Очистка строки от мусора"""
        result = line
        return result

    def parse(self) -> Dict:
        self.parsed_data = {}
        hold_name = None
        new_positions_json_data = {}
        for item in self.raw_data:

            if 'MatePad SE'.lower() in item.lower() and 'Стилус'.lower() in item.lower() \
                    and not any(region_emoji in item for region_emoji in self.EMOJI_TO_COUNTRY.keys()):
                hold_name = item

            if hold_name and hold_name != item:
                item = f'{hold_name} {item}'
                hold_name = None

            if not hold_name:
                if self.line_validation(item):
                    # Преобразовываем строку
                    clean_item = self.line_cleaner(item)  # Очистка от мусора
                    raw_string, item_price = self.extract_price(clean_item)  # Экстракция цены
                    raw_item_name, item_regions = self.extract_regions(raw_string,
                                                                       self.EMOJI_TO_COUNTRY)  # Экстракция регионов
                    is_approved = self.check_approved_position(raw_string)  # Проверка по одобренному словарю

                    if is_approved:
                        for _ in is_approved['parsed_name']:
                            approved_item_name = _
                            if approved_item_name not in self.parsed_data:
                                self.parsed_data[approved_item_name] = {"content": {}}

                            content = self.parsed_data[approved_item_name]["content"]

                            if item_regions:
                                for region in item_regions:
                                    if region not in content or region < content[region]:
                                        content[region] = item_price
                            else:
                                if item_regions not in content or item_regions < content[item_regions]:
                                    content[item_regions] = item_price

                    else:
                        for model, memory, color, region, price in self.line_parser(clean_item, item_regions, item_price):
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

        # Сохраняем все новые позиции в JSON
        if new_positions_json_data:
            self.save_to_json(new_positions_json_data,
                              f'{self.new_positions_json_dir}/{self.file_path.stem}_dictionary')
        return self.parsed_data


raw_data_path = '../Raw_Data/Шерзод.txt'
parser = SherzodParser(raw_data_path)

parser.execute()
