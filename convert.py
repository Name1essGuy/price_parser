"""
Конвертация старого словаря Митино в новый формат:
один ключ = один эмодзи-цвет.

Запуск из PyCharm: правой кнопкой по файлу → Run.
"""

import json
import re
from pathlib import Path

# ---------------- НАСТРОЙКИ ПУТЕЙ ----------------
# Подставьте свои пути (абсолютные или относительно корня проекта)
SRC = Path('src/Data/Dictionaries/Approved/Митино_approved_123.json')               # старый словарь
DST = Path('src/Data/Dictionaries/Approved/Митино_approved.json')           # куда сохранить новый

# ---------------- МАППИНГИ ----------------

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
}

COLOR_EMOJIS = [
    '⚙/🟠',
    '⚫', '⚪', '💖', '🟢', '🩵', '🔵', '⚙', '🟣', '🟡', '⭐',
    '🟠', '❤', '🟤', '🩶', '🤎', '💚', '❄', '👗', '🔴',
    '⚫\ufe0f', '⚪\ufe0f', '💖\ufe0f', '🟢\ufe0f', '🩵\ufe0f',
    '🔵\ufe0f', '⚙\ufe0f', '🟣\ufe0f', '🟡\ufe0f', '⭐\ufe0f',
    '🟠\ufe0f', '❤\ufe0f', '🟤\ufe0f', '🩶\ufe0f', '🤎\ufe0f',
    '💚\ufe0f', '❄\ufe0f', '🔴\ufe0f',
]

# Синонимы цветов — чтобы сопоставлять имя с эмодзи, даже если цвет переименован
COLOR_SYNONYMS = {
    'black':  ['black', 'jetblack'],
    'white':  ['white', 'whitesilver', 'silverwhite'],
    'blue':   ['blue', 'navy', 'silverblue', 'bluesilver'],
    'grey':   ['grey', 'gray', 'natural', 'lightgray'],
    'green':  ['green', 'sage', 'teal'],
    'pink':   ['pink', 'rosegold'],
    'violet': ['violet', 'purple'],
    'gold':   ['gold', 'yellow', 'beige', 'cream'],
    'orange': ['orange', 'desert'],
    'red':    ['red'],
    'brown':  ['brown'],
}


# ---------------- ВСПОМОГАТЕЛЬНЫЕ ----------------

def find_emojis(text: str):
    """Возвращает [(start, end, emoji), ...] для всех эмодзи-цветов в тексте."""
    color_emojis = sorted(COLOR_EMOJIS, key=len, reverse=True)
    found = []
    i = 0
    n = len(text)
    while i < n:
        for e in color_emojis:
            if text.startswith(e, i):
                found.append((i, i + len(e), e))
                i += len(e)
                break
        else:
            i += 1
    return found


def normalize(s: str) -> str:
    return s.lower().replace(' ', '').replace('-', '').replace('_', '')


def ends_with_color(name: str, color: str) -> bool:
    tail = normalize(name)
    for syn in COLOR_SYNONYMS.get(color, [color]):
        if tail.endswith(normalize(syn)):
            return True
    return False


def canonical_color(emoji: str) -> str | None:
    """Возвращает канонический цвет для эмодзи (в т.ч. с U+FE0F)."""
    if emoji in EMOJI_TO_COLOR:
        return EMOJI_TO_COLOR[emoji]
    without_vs = emoji.replace('\ufe0f', '')
    if without_vs in EMOJI_TO_COLOR:
        return EMOJI_TO_COLOR[without_vs]
    return None


def base_without_emojis(key: str, emojis) -> str:
    parts = []
    prev_end = 0
    for start, end, _ in emojis:
        parts.append(key[prev_end:start])
        prev_end = end
    parts.append(key[prev_end:])
    base = ''.join(parts)
    return re.sub(r'\s+', ' ', base).strip()


# ---------------- КОНВЕРТАЦИЯ ----------------

def convert(old: dict) -> dict:
    new_dict = {}

    for key, value in old.items():
        parsed_names = list(value.get('parsed_name', []))
        emojis = find_emojis(key)

        # Нет эмодзи — оставляем как есть
        if not emojis:
            new_dict[key] = value
            continue

        base = base_without_emojis(key, emojis)

        # Сопоставляем эмодзи → имя
        used = set()
        pairs = []  # [(emoji, name_or_None), ...]

        # Проход 1: по каноническому цвету
        # (сначала самые «специфичные» эмодзи — если один цвет встречается дважды,
        #  разные имена всё равно попадут к разным эмодзи)
        for _, _, emoji in emojis:
            color = canonical_color(emoji)
            matched = None
            if color:
                for name in parsed_names:
                    if name in used:
                        continue
                    if ends_with_color(name, color):
                        matched = name
                        break
            if matched:
                used.add(matched)
            pairs.append((emoji, matched))

        # Проход 2: кому не нашли — берём первое неиспользованное имя
        remaining = [n for n in parsed_names if n not in used]
        final_pairs = []
        for emoji, name in pairs:
            if name is None and remaining:
                name = remaining.pop(0)
            final_pairs.append((emoji, name))

        # Если имён больше, чем эмодзи — лишние некуда девать; игнорируем.
        # Если имён меньше — некоторые ключи получат пустой parsed_name.

        # Собираем новые записи
        for emoji, name in final_pairs:
            new_key = f'{base}{emoji}'
            if name is None:
                if new_key not in new_dict:
                    new_dict[new_key] = {'parsed_name': []}
                continue
            if new_key in new_dict:
                if name not in new_dict[new_key]['parsed_name']:
                    new_dict[new_key]['parsed_name'].append(name)
            else:
                new_dict[new_key] = {'parsed_name': [name]}

    return new_dict


# ---------------- ЗАПУСК ----------------

def main():
    src = SRC.resolve()
    dst = DST.resolve()

    print(f'Читаю:  {src}')
    if not src.exists():
        print(f'!! Файл не найден: {src}')
        print('Проверьте переменную SRC в начале скрипта.')
        return

    with open(src, 'r', encoding='utf-8-sig') as f:
        old = json.load(f)

    print(f'Записей в старом словаре: {len(old)}')

    new = convert(old)

    print(f'Записей в новом словаре:  {len(new)}')

    with open(dst, 'w', encoding='utf-8-sig') as f:
        json.dump(new, f, ensure_ascii=False, indent=2)

    print(f'Готово. Сохранено в: {dst}')


if __name__ == '__main__':
    main()