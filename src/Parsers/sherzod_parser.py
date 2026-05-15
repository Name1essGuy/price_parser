from abc import ABC
from base_parser import BaseParser
import re
import variables


class SherzodParser(BaseParser, ABC):
    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['OPPO', 'UMIDIGI', '🔋', 'ASUS', 'Ryzen', 'Ruzen', 'MSI', 'Processor', 'RTX-3050', 'Marshall',
                     'Intel Core', 'MagicBook X14', '₽', 'Slim']
    SKIP_POSITIONS = ['HUAWEI MatePad Pro 12.2 WiFi🇷🇺12/512']

    def remove_price(self, line: str) -> tuple[str, int]:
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

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)

        # Выделение цены и модели
        price_int = 0
        match = re.findall(r'\d+', line)
        if match:
            price_int = max(match, key=int)

        model = line.replace(str(price_int), '').strip()
        model, memory = self.extract_memory(model)

        if flags:
            for flag in flags:
                if not memory:
                    memory = None
                yield [model, memory, color, flag, price_int]
        else:
            yield [model, memory, color, flags, price_int]

    def parse(self) -> list[list[str | int]]:
        self.parsed_data = []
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
                    clean_item = self.line_cleaner(item)
                    item_name, item_price = self.remove_price(item)
                    is_approved = self.check_approved_position(item_name)
                    if is_approved:
                        self.parsed_data.append([is_approved, item_price])
                    else:
                        # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                        # self.parsed_data.append([item])
                        # ==========================
                        # print(f"Обрабатываем: {clean_item}")
                        for model, memory, color, region, price in self.line_parser(clean_item):
                            manufacturer, model = self.standardize_model_name(model, memory)
                            crafted_csv = self.csv_list_crafter(manufacturer, model, memory, color, region, price)
                            new_positions_json_data[item_name] = crafted_csv[0]
                            self.parsed_data.append(crafted_csv)
                        # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                        # self.parsed_data.append([])
                        # ==========================
        if new_positions_json_data:
            self.create_approved_dict(new_positions_json_data)
        return self.parsed_data


raw_data_path = '../Raw_Data/Шерзод.txt'
parser = SherzodParser(raw_data_path)

parser.execute()
