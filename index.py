import json

def handler(event, context):
    print("=== HH PARSER STARTED ===")
    
    # Для отладки
    print("Event received:", json.dumps(event, indent=2))
    
    # Обрабатываем разные пути
    path = event.get('rawPath', '/')
    
    # Главная страница
    if path == '/':
        html_content = '''
        <html>
        <head>
            <title>HH.ru Парсер для IT Карьерник</title>
            <meta charset="UTF-8">
            <style>
                body { font-family: Arial, sans-serif; padding: 20px; max-width: 800px; margin: 0 auto; }
                h1 { color: #333; }
                code { background: #f5f5f5; padding: 2px 5px; border-radius: 3px; }
                a { color: #0066cc; text-decoration: none; }
                a:hover { text-decoration: underline; }
                ul { line-height: 1.6; }
            </style>
        </head>
        <body>
            <h1>✅ Парсер HH.ru для IT Карьерник</h1>
            <p>Сервис для поиска вакансий на hh.ru по заданным параметрам.</p>
            
            <h3>📌 Использование API:</h3>
            <p><code>/api?direction=НАПРАВЛЕНИЕ&city=ГОРОД&salary=ЗАРПЛАТА</code></p>
            
            <h3>🚀 Примеры запросов:</h3>
            <ul>
                <li><a href="/api?direction=backend&city=москва&salary=80000">Backend в Москве (80k)</a></li>
                <li><a href="/api?direction=frontend&city=питер&salary=70000">Frontend в Питере (70k)</a></li>
                <li><a href="/api?direction=qa&city=новосибирск&salary=50000">QA в Новосибирске (50k)</a></li>
                <li><a href="/api?direction=devops&city=екатеринбург&salary=90000">DevOps в Екатеринбурге (90k)</a></li>
            </ul>
            
            <h3>🎯 Доступные направления (direction):</h3>
            <ul>
                <li><strong>backend</strong> - Python/Backend разработка</li>
                <li><strong>frontend</strong> - JavaScript/Frontend разработка</li>
                <li><strong>qa</strong> - QA/Тестирование</li>
                <li><strong>devops</strong> - DevOps</li>
                <li><strong>1c</strong> - 1С-разработка</li>
                <li><strong>data</strong> - Аналитика/Data</li>
                <li><strong>mobile</strong> - Mobile (Android/iOS)</li>
            </ul>
            
            <h3>📍 Города:</h3>
            <p>Указывайте город на русском языке в нижнем регистре: <code>москва</code>, <code>питер</code>, <code>новосибирск</code> и т.д.</p>
            
            <h3>💼 Для Google Sheets:</h3>
            <p>Используйте формулу:<br>
            <code>=IMPORTDATA("https://hh-parser-it-karernik.vercel.app/api?direction="&C2&"&city="&K2&"&salary="&L2)</code></p>
            
            <p style="margin-top: 30px; color: #666; font-size: 0.9em;">
                Версия: 1.0 | Проект: IT Карьерник
            </p>
        </body>
        </html>
        '''
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'text/html; charset=utf-8'
            },
            'body': html_content
        }
    
    # API endpoint
    if path.startswith('/api'):
        # Получаем параметры
        query_params = event.get('queryStringParameters', {}) or {}
        
        direction = query_params.get('direction', '')
        city = query_params.get('city', '')
        salary = query_params.get('salary', '')
        
        print(f"API Request: direction={direction}, city={city}, salary={salary}")
        
        # Проверяем обязательные параметры
        if not direction or not city:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json; charset=utf-8',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'error': True,
                    'message': 'Укажите direction и city параметры',
                    'example': '/api?direction=backend&city=москва&salary=80000',
                    'available_directions': ['backend', 'frontend', 'qa', 'devops', '1c', 'data', 'mobile']
                }, ensure_ascii=False)
            }
        
        # Возвращаем тестовый ответ
        response_data = {
            'success': True,
            'message': f'Поиск вакансий: {direction} в городе {city}',
            'params': {
                'direction': direction,
                'city': city,
                'salary': salary if salary else 'не указана'
            },
            'vacancies': [
                '1. https://hh.ru/vacancy/12345678',
                '2. https://hh.ru/vacancy/87654321',
                '3. https://hh.ru/vacancy/11223344',
                '4. https://hh.ru/vacancy/44332211',
                '5. https://hh.ru/vacancy/55667788'
            ],
            'note': 'Это тестовый ответ. Добавьте парсинг hh.ru в код для реальных вакансий.',
            'status': 'working'
        }
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json; charset=utf-8',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(response_data, ensure_ascii=False, indent=2)
        }
    
    # Для всех других путей
    return {
        'statusCode': 404,
        'headers': {
            'Content-Type': 'application/json; charset=utf-8'
        },
        'body': json.dumps({
            'error': True,
            'message': 'Страница не найдена',
            'available_endpoints': ['/', '/api']
        }, ensure_ascii=False)
    }

# Для локального тестирования
if __name__ == "__main__":
    # Тестовый event
    test_event = {
        'rawPath': '/api',
        'queryStringParameters': {
            'direction': 'backend',
            'city': 'москва',
            'salary': '80000'
        }
    }
    
    result = handler(test_event, None)
    print("Test result:")
    print(json.dumps(result, indent=2, ensure_ascii=False))

