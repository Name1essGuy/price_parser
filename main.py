# TODO Маме на проверку:
#  YouTakeAll
#  LexMag
#  MiOpt
#  Шерзод
#  Шухрат


# TODO Сделать создание словаря для YouTakeAll

from src.Parsers.base_parser import BaseParser
from src.Parsers.mi77_parser import Mi77Parser
from src.Parsers.a24_parser import A24Parser
from src.Parsers.lexmag_parser import LexMagParser
from src.Parsers.likemob_parser import LikeMobParser
from src.Parsers.mihonor_parser import MiHonorParser
from src.Parsers.miopt_parser import MiOptParser
from src.Parsers.mitino_parser import MitinoParser
from src.Parsers.rustam_parser import RustamParser
from src.Parsers.sherzod_parser import SherzodParser
from src.Parsers.shukhrat_parser import ShukhratParser
from src.Parsers.you_take_all_parser import YouTakeAllParser
from src.Parsers.our_price_parser import OurPriceParser
from pathlib import Path
import json
import csv
import os


def read_csv(file_path):
    csv_data = []
    with open(file_path, 'r', newline='', encoding='utf-8-sig') as file:
        reader = csv.reader(file, delimiter=';')
        for row in reader:
            csv_data.append(row)
    return csv_data


def write_file(file_path, data):
    """Запись распаршеных данных в файл формата csv"""
    with open(file_path, "w", newline='', encoding='utf-8-sig') as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerows(data)


def make_price(supplier: BaseParser, current_price: list[list[str]], item_relations: dict):
    result = current_price
    supplier_data = supplier.get_parsed_data
    supplier_data.insert(0, [supplier.get_supplier_name])
    global column_counter

    column_counter += 1
    for index, item in enumerate(supplier_data):
        if index != 0:
            model_name = item[0]
            model_price = item[1]
            if model_name in item_relations.keys():
                result[item_relations[model_name]].append(model_price)
            else:
                # TODO Записывать в ненайденные
                pass
        else:
            result[0].append(item[0])

    for row in result:
        if len(row) < column_counter:
            row.append('')

    return result


output_dir = Path('./src/Parsed_Data')
json_dump_dir = Path('./src/Data/Dictionaries/New')

mi77_file_path = './src/Raw_Data/mi77.txt'
a24_file_path = './src/Raw_Data/A24.txt'
lexmag_file_path = './src/Raw_Data/Lexmag.txt'
likemob_file_path = './src/Raw_Data/LikeMob.txt'
mihonor_file_path = './src/Raw_Data/MiHonor.txt'
miopt_file_path = './src/Raw_Data/MiOpt.txt'
mitino_file_path = './src/Raw_Data/Митино.txt'
rustam_file_path = './src/Raw_Data/Рустам.txt'
sherzod_file_path = './src/Raw_Data/Шерзод.txt'
shukhrat_file_path = './src/Raw_Data/Шухрат.txt'
youtakeall_file_path = './src/Raw_Data/YouTakeAll.txt'
our_price_path = './src/Raw_Data/our_price.csv'

mi77_parser = Mi77Parser(mi77_file_path, output_dir, json_dump_dir)
a24_parser = A24Parser(a24_file_path, output_dir, json_dump_dir)
lexmag_parser = LexMagParser(lexmag_file_path, output_dir, json_dump_dir)
likemob_parser = LikeMobParser(likemob_file_path, output_dir, json_dump_dir)
mihonor_parser = MiHonorParser(mihonor_file_path, output_dir, json_dump_dir)
miopt_parser = MiOptParser(miopt_file_path, output_dir, json_dump_dir)
mitino_parser = MitinoParser(mitino_file_path, output_dir, json_dump_dir)
rustam_parser = RustamParser(rustam_file_path, output_dir, json_dump_dir)
sherzod_parser = SherzodParser(sherzod_file_path, output_dir, json_dump_dir)
shukhrat_parser = ShukhratParser(shukhrat_file_path, output_dir, json_dump_dir)
youtakeall_parser = YouTakeAllParser(youtakeall_file_path, output_dir, json_dump_dir)
our_price_parser = OurPriceParser(our_price_path, output_dir, json_dump_dir)

mi77_parser.execute()
a24_parser.execute()
lexmag_parser.execute()
likemob_parser.execute()
mihonor_parser.execute()
miopt_parser.execute()
mitino_parser.execute()
rustam_parser.execute()
sherzod_parser.execute()
shukhrat_parser.execute()
youtakeall_parser.execute()
our_price_parser.execute()

column_counter = 1
relations = {}
nomenclature = read_csv('./src/Raw_Data/our_price.csv')
parsed_data_dir = './src/Parsed_Data'
all_parsers = [mi77_parser, a24_parser, lexmag_parser, likemob_parser, mihonor_parser, miopt_parser, mitino_parser,
               rustam_parser, sherzod_parser, shukhrat_parser, youtakeall_parser]

for row, elements in enumerate(our_price_parser.get_parsed_data):
    for element in elements:
        if element in relations.keys():
            # TODO ВОЗМОЖНО +1 А НЕ +2
            relations[f'{element} {row + 1}'] = row + 1
        else:
            relations[element] = row + 1

for parser in all_parsers:
    nomenclature = make_price(parser, nomenclature, relations)

write_file('Результат.csv', nomenclature)
