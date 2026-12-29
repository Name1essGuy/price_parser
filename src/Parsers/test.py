"""
Запуск MitinoParser только для одного файла ../raw_data/Митино.txt
без использования main.
"""

from pathlib import Path

from mitino_parser_new import MitinoParser   # ← подставьте реальное имя модуля


if __name__ == '__main__':
    # ---- Пути ----
    raw_file = Path('../raw_data/Митино.txt').resolve()

    output_dir = Path('../Parsed_Data')
    new_positions_dir = Path('../Data/Dictionaries/New')

    # ---- Проверки перед запуском ----
    if not raw_file.exists():
        raise FileNotFoundError(f'Нет входного файла: {raw_file}')

    print(f'Входной файл: {raw_file}')
    print(f'Размер:       {raw_file.stat().st_size} байт')
    print(f'output_dir:   {output_dir.resolve()}')
    print(f'new_positions:{new_positions_dir.resolve()}')

    # ---- Создаём парсер ----
    parser = MitinoParser(
        file_path=raw_file,
        output_dir=output_dir,
        new_positions_json_dir=new_positions_dir,
    )

    # ---- Загружаем строки ----
    # Если BaseParser сам не читает файл — сделаем это здесь.
    # Попробуйте сначала так; если parse() упадёт на self.raw_data is None,
    # раскомментируйте блок ниже.
    if parser.raw_data is None:
        parser.raw_data = raw_file.read_text(encoding='utf-8').splitlines()

    print(f'Строк загружено: {len(parser.raw_data)}')

    # ---- Запуск ----
    result = parser.parse()

    # ---- Итог ----
    print()
    print('=' * 60)
    print(f'Готово. Распарсено позиций: {len(result)}')
    print(f'Файл с новыми позициями: '
          f'{new_positions_dir / (raw_file.stem + "_dictionary.json")}')
    print(f'Папка с итогом:          {parser.output_dir}')
    print('=' * 60)