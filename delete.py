"""
Оставляет в словаре только те позиции, у которых в parsed_name больше одной строки.

Запуск из PyCharm: правой кнопкой по файлу → Run.
"""

import json
from pathlib import Path

# ---------------- НАСТРОЙКИ ПУТЕЙ ----------------
BASE = Path(__file__).resolve().parent

SRC = BASE / 'src/Data/Dictionaries/Approved/Митино_approved_new.json'          # входной файл
DST = BASE / 'src/Data/Dictionaries/Approved/Митино_approved_filtered.json'        # выходной файл

# Минимальное количество строк в parsed_name, чтобы запись попала в выходной файл
MIN_PARSED_NAMES = 2


def main():
    src = SRC.resolve()
    dst = DST.resolve()

    print(f'Читаю:  {src}')
    if not src.exists():
        print(f'!! Файл не найден: {src}')
        print('Проверьте переменную SRC в начале скрипта.')
        return

    with open(src, 'r', encoding='utf-8-sig') as f:
        data = json.load(f)

    total = len(data)
    print(f'Всего записей: {total}')

    filtered = {}
    for key, value in data.items():
        parsed_names = value.get('parsed_name', [])
        if isinstance(parsed_names, list) and len(parsed_names) >= MIN_PARSED_NAMES:
            filtered[key] = value

    print(f'Записей с >1 parsed_name: {len(filtered)}')

    with open(dst, 'w', encoding='utf-8-sig') as f:
        json.dump(filtered, f, ensure_ascii=False, indent=2)

    print(f'Готово. Сохранено в: {dst}')


if __name__ == '__main__':
    main()