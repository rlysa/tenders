import json
import os

from config import PROJECT_ROOT


def load_json(file_path='services_description.json'):
    with open(os.path.join(PROJECT_ROOT, file_path), 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, dict) and 'categories' in data:
        categories = data['categories']
    elif isinstance(data, list):
        categories = data
    else:
        categories = [data]

    result = []
    for category in categories:
        cat_name = category.get('name', '')
        cat_desc = category.get('description', '')

        services_list = []
        for service in category.get('services', []):
            parts = []
            desc = service.get('description', '')
            if desc:
                parts.append(f"Обобщение: {desc}")
            hl = service.get('high-level-services', '')
            if hl:
                parts.append(f"Верхнеуровневые услуги: {hl}")
            techs = service.get('technologies', [])
            if techs:
                parts.append(f"Используемые технологии: {', '.join(techs)}.")

            full_desc = '\n'.join(parts)
            services_list.append({
                'name': service.get('name', ''),
                'description': full_desc
            })

        result.append({
            'name': cat_name,
            'description': cat_desc,
            'services': services_list
        })

    return result
