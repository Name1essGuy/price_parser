from abc import ABC
from base_parser import BaseParser
import variables
import re
from typing import Dict


class MobileCityParser(BaseParser, ABC):

    def line_validation(self, line) -> bool:
        if '₽' not in line:
            return False
        return True

    def line_cleaner(self, line) -> str:
        pattern = r'\[.*?\].*?: '
        result = re.sub(pattern, '', line)
        return result

    def extract_price(self, line: str) -> tuple[str, int]:
        """
        Извлекает цену и знак рубля из строки.
        Возвращает кортеж (строка без цены и знака рубля, цена)
        """
        # Находим позицию знака ₽
        rub_pos = line.find('₽')

        if rub_pos == -1:
            # Если знак рубля не найден, возвращаем исходную строку и 0
            return line, 0

        # Ищем начало цены (ищем цифры перед знаком ₽)
        price_end = rub_pos
        price_start = price_end - 1

        # Двигаемся влево, пока находим цифры
        while price_start >= 0 and line[price_start].isdigit():
            price_start -= 1

        # Начало цены - позиция после последнего не-цифрового символа
        price_start += 1

        # Извлекаем цену
        price_str = line[price_start:price_end]
        price = int(price_str)

        # Формируем строку без цены и знака рубля
        # Убираем цену и знак ₽, но оставляем остальные символы
        new_line = line[:price_start] + line[rub_pos + 1:]

        return new_line, price

    def parse_basic(self) -> Dict:
        # Переменные
        self.parsed_data = {}  # Финальные распаршенные позиции (JSON)
        new_positions_json_data = {}  # Позиции, которых нет в одобренном словаре (JSON)

        # Парс
        for item in self.raw_data:
            item = item.replace('—', '–')  # Чтобы было проще обрабатывать цену

            # Валидация строки
            if self.line_validation(item):

                # Преобразовываем строку
                clean_item = self.line_cleaner(item)  # Очистка от мусора
                raw_string, item_price = self.extract_price(clean_item)  # Экстракция цены
                raw_item_name, item_regions = self.extract_regions(raw_string,
                                                                   self.EMOJI_TO_COUNTRY)  # Экстракция регионов
                is_approved = self.check_approved_position(raw_item_name)  # Проверка по одобренному словарю

                # Совпадение с одобренной позицией
                if is_approved:
                    for _ in is_approved['parsed_name']:
                        approved_item_name = _
                        if approved_item_name not in self.parsed_data:
                            self.parsed_data[approved_item_name] = {"content": {}}

                        content = self.parsed_data[approved_item_name]["content"]

                        if item_regions:
                            for region in item_regions:
                                if region not in content or item_price < content[region]:
                                    content[region] = item_price
                        else:
                            if item_regions not in content or item_price < content[item_regions]:
                                content[item_regions] = item_price

                # Позиция не найдена в одобренных
                else:
                    # Разбивка позиции на оставшиеся части
                    for model, memory, color, region, price in self.line_parser(raw_item_name, item_regions,
                                                                                item_price):
                        manufacturer, model = self.standardize_model_name(model, memory)
                        parsed_item_name, parsed_item_region, parsed_item_price = self.data_crafter(manufacturer, model,
                                                                                                    memory, color,
                                                                                                    region, price)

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

    def parse(self) -> Dict:
        # Переменные
        self.parsed_data = {}  # Финальные распаршенные позиции (JSON)
        new_positions_json_data = {}  # Позиции, которых нет в одобренном словаре (JSON)
        hold_name = None  # Для хранения названия без цены

        # Парс
        for item in self.raw_data:
            print(item)
            item = item.replace('—', '–').strip()

            # Проверяем наличие знака рубля
            has_ruble = '₽' in item

            # Проверяем, является ли строка названием (есть память или цвет)
            is_name = any(trigger in item.lower() for trigger in ['gb ', 'tb ', '/', '5g'])

            # Флаг, указывающий, что строка готова к обработке
            is_ready_for_parsing = False

            if not has_ruble:
                # Строка без рубля
                if is_name:
                    # Это название - сохраняем для склеивания
                    hold_name = item
                else:
                    # Это заголовок или служебная информация - сбрасываем hold_name
                    hold_name = None
                    print(f'====== INFO: Skipping header/irrelevant line: {item} ======')
                continue  # Переходим к следующей итерации, так как строка без рубля не может быть полной
            else:
                # Строка с рублём
                if hold_name is not None:
                    # Склеиваем сохраненное название с текущей строкой
                    item = f'{hold_name} {item}'
                    hold_name = None  # Сбрасываем после склеивания
                    is_ready_for_parsing = True
                elif is_name:
                    # Цельная строка (есть и название, и цена)
                    is_ready_for_parsing = True
                else:
                    # Строка с ценой, но без названия - предупреждение
                    print(f'====== WARNING: Price without name: {item} ======')
                    continue  # Пропускаем такую строку

            # Валидация и парсинг запускаются только для полных позиций
            if is_ready_for_parsing and self.line_validation(item):
                print(f'        final_item: {item}')
                # Преобразовываем строку
                clean_item = self.line_cleaner(item)  # Очистка от мусора
                raw_string, item_price = self.extract_price(clean_item)  # Экстракция цены
                raw_item_name, item_regions = self.extract_regions(raw_string,
                                                                   self.EMOJI_TO_COUNTRY)  # Экстракция регионов
                is_approved = self.check_approved_position(raw_item_name)  # Проверка по одобренному словарю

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
                            # Если регион не указан, используем "unknown"
                            region = "unknown"
                            if region not in content or item_price < content[region]:
                                content[region] = item_price

                # Позиция не найдена в одобренных
                else:
                    # Разбивка позиции на оставшиеся части
                    for model, memory, color, region, price in self.line_parser(raw_item_name, item_regions,
                                                                                item_price):
                        manufacturer, model = self.standardize_model_name(model, memory)
                        parsed_item_name, parsed_item_region, parsed_item_price = self.data_crafter(
                            manufacturer, model, memory, color, region, price
                        )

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

        # Проверяем, не осталось ли название без цены
        if hold_name is not None:
            print(f'====== WARNING: Unmatched name without price: {hold_name} ======')

        # Сохраняем все новые позиции в JSON
        if new_positions_json_data:
            self.save_to_json(new_positions_json_data,
                              f'{self.new_positions_json_dir}/{self.file_path.stem}_dictionary')
        return self.parsed_data


raw_data_path = '../Raw_Data/MobileCity.txt'
parser = MobileCityParser(raw_data_path)

parser.execute()