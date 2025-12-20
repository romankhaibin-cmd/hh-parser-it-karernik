import json

def handler(event, context):
    print("=== HH PARSER STARTED ===")
    
    # Для отладки - выводим event
    print("Event received:", json.dumps(event, indent=2))
    
    # Обрабатываем разные пути
    path = event.get('rawPath', '/')
    
    # Главная страница
    if path == '/':
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'text/html; charset=utf-8'
            },
            'body': '''
            <html>
            <head><title>HH.ru Парсер для IT Карьерник</title></head>
            <body style="font-family: Arial; padding: 20px;">
                <h1>✅ Парсер работает!</h1>
                <p>Используйте API endpoint:</p>
                <p><code>/api?direction=НАПРАВЛЕНИЕ&city=ГОРОД&salary=ЗАРПЛАТА</code></p>
                
                <h3>Примеры:</h3>
                <ul>
                    <li><a href="/api?direction=backend&city=москва&salary=80000">Backend в Москве</a></li>
                    <li><a href="/api?direction=frontend&city=питер&salary=70000">Frontend в Питере</a></li>
                    <li><a href="/api?direction=qa&city=новосибирск">QA в Новосибирске</a></li>
                </ul>
                
                <h3>Доступные направления:</h3>
                <ul>
                    <li>backend (Python/Backend)</li>
                    <li>frontend (JavaScript/Frontend)</li>
                    <li>qa (QA/Тестирование)</li>
                    <li>devops (DevOps)</li>
                    <li>1c (1С-разработка)</li>
                    <li>data (Аналитика/Data)</li>
                    <li>mobile (Mobile Android/iOS)</li>
                </ul>
            </body>
            </html>
            '''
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
                    'example': '/api?direction=backend&city=москва&salary=80000'
                }, ensure_ascii=False)
            }
        
        # Возвращаем тестовый ответ
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json; charset=utf-8',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'success': True,
                'message': f'Поиск {direction} в {city}',
                'params': {
                    'direction': direction,
                    'city': city,
                    'salary': salary if salary else 'не указана'
                },
                'vacancies': [
                    '1. https://hh.ru/vacancy/test1',
                    '2. https://hh.ru/vacancy/test2',
                    '3. https://hh.ru/vacancy/test3'
                ],
                'note': 'Это тестовый ответ. Добавьте парсинг hh.ru в код.'
            }, ensure_ascii=False)
        }
    
    # Для всех других путей
    return {
        'statusCode': 404,
        'headers': {'Content-Type': 'text/plain; charset=utf-8'},
        'body': '404 - Страница не найдена. Используйте / или /api'
    }

"Fix function crash"
