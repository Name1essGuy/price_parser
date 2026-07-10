import os
import json


def update_json_file(source_file_path, target_file_path):
    """
    Копирует содержимое из source_file_path в target_file_path.
    """
    # 1. Читаем данные из файла-источника
    print(f'Читаем из {source_file_path}')
    with open(source_file_path, 'r', encoding='utf-8-sig') as f:
        source_data = json.load(f)

    # 2. Читаем данные из файла-цели
    with open(target_file_path, 'r', encoding='utf-8-sig') as f:
        target_data = json.load(f)

    # 3. Обновляем целевые данные данными из источника
    target_data.update(source_data)

    print(f'Записываем в {target_file_path}')
    # 4. Записываем обновленные данные обратно в файл-цель
    with open(target_file_path, 'w', encoding='utf-8-sig') as f:
        json.dump(target_data, f, ensure_ascii=False, indent=2)

    # 5. Удаляем файл-источник
    os.remove(source_file_path)
    print(f"Файл {source_file_path} успешно удален\n")


new_dictionaries_path = './src/Data/Dictionaries/New'
approved_dictionaries_path = './src/Data/Dictionaries/Approved'

# Получаем список файлов в папке Approved
approved_dictionaries_files = os.listdir(approved_dictionaries_path)

# Создаем маппинг: {имя_поставщика: полный_путь_к_файлу}
approved_dictionaries_mapping = {}
for filename in approved_dictionaries_files:
    file_path = os.path.join(approved_dictionaries_path, filename)
    if os.path.isfile(file_path):
        supplier_name = filename.rsplit("_", 1)[0]
        approved_dictionaries_mapping[supplier_name] = file_path

# Получаем список файлов в папке New
new_dictionaries_files = os.listdir(new_dictionaries_path)

if new_dictionaries_files:
    for filename in new_dictionaries_files:
        file_path = os.path.join(new_dictionaries_path, filename)

        if os.path.isfile(file_path):
            supplier_name = filename.rsplit("_", 1)[0]

            if supplier_name in approved_dictionaries_mapping:
                update_json_file(file_path, approved_dictionaries_mapping[supplier_name])
            else:
                print(f"⚠️ Нет соответствующего файла для {supplier_name} в Approved")