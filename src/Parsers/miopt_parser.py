from abc import ABC
from base_parser import BaseParser
import variables


class MiOptParser(BaseParser, ABC):

    # Константы для маппинга флага в текст
    EMOJI_TO_COUNTRY = variables.EMOJI_TO_COUNTRY

    # Константы для сбора цвета
    COLOR = variables.COLORS

    # Константы для пропуска позиций
    SKIP_PATTERNS = ['NFC']

    def line_validation(self, line) -> bool:
        if '₽' in line:
            return True

        if any(char.isdigit() for char in line):
            return True

        return False

    def line_cleaner(self, line) -> str:
        """Очистка строки от мусора"""
        result = line
        for pattern in self.SKIP_PATTERNS:
            result = result.replace(pattern, '')
        return result

    def line_parser(self, line):
        """Генератор комбинаций региона и цвета для позиции"""
        # Сбор всех регионов позиции
        line, flags = self.determine_regions(line, self.EMOJI_TO_COUNTRY)

        # Выделение цвета/цветов позиции
        line, color = self.determine_color(line, self.COLOR)

        # Выделение цены и модели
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

    def remove_price(self, line: str) -> tuple[str, int]:
        """
        Выделяет цену из строки и возвращает очищенную строку и цену.

        Args:
            line: Строка вида "Honor X5C 4/64GB Gray 6000₽🇷🇺"

        Returns:
            Кортеж (очищенная_строка, цена)
        """
        # Находим позицию символа ₽
        ruble_pos = line.find('₽')

        if ruble_pos == -1:
            # Если символ ₽ не найден, возвращаем исходную строку и 0
            return line, 0

        # Ищем начало цены (цифры слева от ₽)
        start = ruble_pos - 1
        while start >= 0 and line[start].isdigit():
            start -= 1
        start += 1  # Возвращаемся к первой цифре

        # Извлекаем цену с символом ₽
        price_with_ruble = line[start:ruble_pos + 1]

        # Извлекаем только цифры для цены
        price_value = ''.join(filter(str.isdigit, price_with_ruble))
        price = int(price_value) if price_value else 0

        # Очищаем строку: удаляем цену с символом ₽
        cleaned_line = line[:start] + line[ruble_pos + 1:]

        return cleaned_line.strip(), price

    def parse(self) -> list[list[str | int]]:
        self.parsed_data = []
        new_positions_json_data = {}
        for item in self.raw_data:
            if self.line_validation(item):

                if '₽' not in item:
                    model_part = item
                elif '₽' in item and model_part:
                    item = f'{model_part} {item}'
                    model_part = None

                if not model_part:
                    # Очищаем позицию от ненужных смайлов
                    clean_item = self.line_cleaner(item)
                    item_name, item_price = self.remove_price(clean_item)
                    is_approved = self.check_approved_position(item_name)

                    if is_approved:
                        # Если это список (несколько регионов)
                        if isinstance(is_approved, list):
                            for approved_name in is_approved:
                                self.parsed_data.append([approved_name, item_price])
                        else:
                            # Если это строка (один регион)
                            self.parsed_data.append([is_approved, item_price])
                    else:
                        # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                        # self.parsed_data.append([item])
                        # ==========================
                        # print(f"Обрабатываем: {clean_item}")

                        # Разбиваем позицию на модель, память, цвет, регион и цену и записываем её
                        for model, memory, color, region, price in self.line_parser(clean_item):
                            manufacturer, model = self.standardize_model_name(model, memory)
                            crafted_csv = self.csv_list_crafter(manufacturer, model, memory, color, region, price)
                            new_positions_json_data[item_name] = crafted_csv[0]
                            self.parsed_data.append(crafted_csv)
                        # TODO УДАЛИТЬ ПОСЛЕ ОТЛАДКИ
                        # self.parsed_data.append([])
                        # ==========================
        self.create_approved_dict(new_positions_json_data)
        return self.parsed_data


raw_data_path = '../Raw_Data/MiOpt.txt'
parser = MiOptParser(raw_data_path)

parser.execute()
