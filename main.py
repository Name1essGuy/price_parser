# from src.Parsers.base_parser import BaseParser
# from src.Parsers.mi77_parser import Mi77Parser
# from src.Parsers.a24_parser import A24Parser
# from src.Parsers.lexmag_parser import LexMagParser
# from src.Parsers.likemob_parser import LikeMobParser
# from src.Parsers.mihonor_parser import MiHonorParser
# from src.Parsers.miopt_parser import MiOptParser
# from src.Parsers.mitino_parser import MitinoParser
# from src.Parsers.rustam_parser import RustamParser
# from src.Parsers.sherzod_parser import SherzodParser
# from src.Parsers.shukhrat_parser import ShukhratParser
# from src.Parsers.you_take_all_parser import YouTakeAllParser
# from src.Parsers.our_price_parser import OurPriceParser
from pathlib import Path
import json
import csv
import os
from typing import Dict, Any
from datetime import datetime

# TODO PARSERS:
#  [x] Митино - базовый
#  [x] Mi77 - базовый
#  [x] Шухрат - базовый
#  [ ] Шерзод
#  [x] Рустам - базовый
#  [x] YouTakeAll
#  [x] MiOpt
#  [x] MiHonor - базовый
#  [x] LikeMob - базовый
#  [ ] LexMag - базовый
#  [x] A24 - базовый


def read_json(filename: str) -> Dict | None:
    """Читает JSON файл и возвращает данные"""
    try:
        with open(filename, 'r', encoding='utf-8-sig') as file:
            data = json.load(file)
            return data
    except FileNotFoundError:
        print(f"Файл {filename} не найден")
        return None
    except json.JSONDecodeError as e:
        print(f"Ошибка парсинга JSON: {e}")
        return None


def load_prices(directory: str) -> Dict | None:
    result = {}

    for file_path in Path(directory).glob('*.json'):
        key = f"{file_path.stem}"

        with open(file_path, 'r', encoding='utf-8-sig') as file:
            result[key] = json.load(file)

    return result if result else None


def create_inverted_prices_dict(data: Dict) -> Dict | None:
    result = {}

    for key, value in data.items():
        parsed_name = value.get('parsed_name')
        if parsed_name:
            if parsed_name not in result:
                result[parsed_name] = [key]
            else:
                result[parsed_name].append(key)

    return result if result else None


def save_to_json(data, file_path):
        """Сохраняет JSON"""
        with open(f'{file_path}.json', 'w', encoding='utf-8-sig') as file:
            json.dump(data, file, ensure_ascii=False, indent=2)


def craft_csv(price_data: Dict, suppliers: list[str]) -> list[Dict]:
    result = [{'Название': None, **{supplier: None for supplier in suppliers}}]

    for price_row, item_data in price_data.items():
        if 'Apple' in item_data['parsed_name']:

            # Берём только 'Рустам' или 'Митино'
            allowed_keys = {'Рустам', 'Митино'}

            # Добавляем LikeMob для Аирподсов
            if 'AirPods' in item_data['parsed_name']:
                allowed_keys.update({'LikeMob'})

            filtered_content = {
                key: value for key, value in item_data['content'].items()
                if key in allowed_keys
            }

            result.append({'Название': item_data['raw_name'], **filtered_content})

        else:
            result.append({'Название': item_data['raw_name'], **item_data['content']})

    return result


def clean_duplicates(data):
    """
    Оставляет полные данные только для первого вхождения каждого названия,
    для остальных дубликатов оставляет только ключ "Название"
    """
    seen = set()
    result = []

    for item in data:
        name = item.get('Название')

        # Пропускаем заголовок (где Название = None)
        if name is None:
            result.append(item)
            continue

        if name in seen:
            # Это дубликат - оставляем только название
            result.append({'Название': name})
        else:
            # Первое вхождение - оставляем все данные
            result.append(item)
            seen.add(name)

    return result


def write_csv(data: list[Any], workdir: str = '.') -> None:
    with open(f'{workdir}/Результат.csv', 'w', newline='', encoding='utf-8-sig') as file:
        writer = csv.DictWriter(file, fieldnames=data[0].keys(), delimiter=';')
        writer.writeheader()
        writer.writerows(data[1:])


def write_missing_positions(data: list[Any], workdir: str = '.') -> None:
    with open(f'{workdir}/Отсутствующие_позиции.csv', 'w', newline='', encoding='utf-8-sig') as file:
        writer = csv.writer(file, delimiter=';')
        writer.writerows(data)


def check_for_missing_positions(supplier_data: Dict, inverted_dict: Dict):
    result = []

    for supplier, data in supplier_data.items():
        result.append([supplier])
        for key, value in data.items():
            if key not in inverted_dict.keys():
                items = [f'{key} {region}' if region != 'null' else key for region in value['content'].keys()]
                for item in items:
                    result.append([item])
        result.append([])

    return result


def update_price_with_supplier_data(supplier_price_data, our_price, inverted_dict) -> Dict:

    result = our_price

    for supplier_name, items in supplier_price_data.items():
        for item in items:
            if item in inverted_dict.keys():
                target_indexes = inverted_dict[item]
                price = supplier_price_data[supplier_name][item]['content']

                for index in target_indexes:
                    target_region = result[index]['region'][0]
                    target_content = result[index]['content']

                    if target_region == 'RU':
                        if target_region in price:
                            if supplier_name not in target_content or price[target_region] < target_content[
                                supplier_name]:
                                target_content[supplier_name] = price[target_region]

                    elif target_region == 'EU':
                        for target_region in price:
                            if target_region not in ['RU', 'GB']:
                                if supplier_name not in target_content or \
                                        price[target_region] < target_content[supplier_name]:
                                    target_content[supplier_name] = price[target_region]

                    elif target_region is None:
                        restricted_regions = ['GB']

                        # Ищем аналогичную позицию с другими регионами и не добавляем их в ячейку
                        if len(target_indexes) > 1:
                            regions = []
                            for target_index in target_indexes:
                                regions += result[target_index]["region"]
                            restricted_regions += [region for region in regions if region is not None]

                        for target_region in price:
                            if target_region not in restricted_regions:
                                if supplier_name not in target_content or \
                                        price[target_region] < target_content[supplier_name]:
                                    target_content[supplier_name] = price[target_region]
                    else:
                        if target_region in price:
                            if supplier_name not in target_content or price[target_region] < target_content[
                                supplier_name]:
                                target_content[supplier_name] = price[target_region]

    return result


current_datetime = datetime.now().strftime("%Y-%m-%d")
parsed_prices_directory = f'./src/Parsed_Data/{current_datetime}'
supplier_price_data = load_prices(parsed_prices_directory)

our_price = supplier_price_data.pop('our_price')
suppliers = [key for key in supplier_price_data.keys()]
inverted_dict = create_inverted_prices_dict(our_price)

print(supplier_price_data.keys())

our_price = update_price_with_supplier_data(supplier_price_data, our_price, inverted_dict)
missing_positions = check_for_missing_positions(supplier_price_data, inverted_dict)

crafted_csv = craft_csv(our_price, suppliers)
crafted_csv = clean_duplicates(crafted_csv)

write_csv(crafted_csv)
write_missing_positions(missing_positions)