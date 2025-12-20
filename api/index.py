from http.server import BaseHTTPRequestHandler
import json
import requests
from bs4 import BeautifulSoup

# Карта направлений: русское название → значение в столбце C
DIRECTION_MAP = {
    "python / backend": "backend",
    "javascript / frontend": "frontend",  
    "qa / тестирование": "qa",
    "devops": "devops",
    "1с-разработка": "1c",
    "аналитика / data": "data",
    "mobile (android/ios)": "mobile"
}

# Поисковые запросы для hh.ru для каждого направления
SEARCH_QUERIES = {
    "backend": "Python разработчик Junior OR Backend разработчик Junior",
    "frontend": "JavaScript разработчик Junior OR Frontend разработчик Junior OR React разработчик Junior",
    "qa": "QA инженер Junior OR Тестировщик Junior",
    "devops": "DevOps инженер Junior",
    "1c": "1С программист Junior OR 1С разработчик Junior",
    "data": "Data Analyst Junior OR Аналитик данных Junior",
    "mobile": "Android разработчик Junior OR iOS разработчик Junior OR Mobile разработчик Junior"
}

# ПОЛНЫЙ СПИСОК ГОРОДОВ И ИХ ID НА HH.RU (ОБЯЗАТЕЛЬНО!)
CITY_TO_ID = {
    "москва": 1,
    "санкт-петербург": 2,
    "екатеринбург": 3,
    "новосибирск": 4,
    "казань": 36,
    "нижний новгород": 66,
    "челябинск": 27,
    "самара": 76,
    "омск": 54,
    "ростов-на-дону": 83,
    "уфа": 90,
    "красноярск": 58,
    "воронеж": 89,
    "пермь": 63,
    "волгоград": 28,
    "краснодар": 53,
    "саратов": 72,
    "тюмень": 91,
    "тольятти": 87,
    "ижевск": 52,
    "барнаул": 12,
    "ульяновск": 93,
    "иркутск": 51,
    "хабаровск": 50,
    "ярославль": 97,
    "владивосток": 38,
    "махачкала": 62,
    "томск": 88,
    "оренбург": 69,
    "кемерово": 56,
    "рязань": 74,
    "астрахань": 11,
    "пенза": 71,
    "липецк": 60,
    "тула": 92,
    "киров": 57,
    "чебоксары": 29,
    "калининград": 55,
    "ставрополь": 82,
    "сочи": 79,
    "улан-удэ": 94,
    "курск": 59,
    "сургут": 84,
    "тверь": 78,
    "магнитогорск": 61,
    "набережные челны": 67,
    "грозный": 49,
    "брянск": 35,
    "иваново": 52,
    "владимир": 38,
    "чита": 59,
    "симферополь": 77,
    "калуга": 55,
    "белгород": 33,
    "волжский": 40,
    "вологда": 41,
    "смоленск": 79,
    "саранск": 73,
    "курган": 59,
    "череповец": 32,
    "архангельск": 10,
    "владикавказ": 42,
    "нижневартовск": 68,
    "орёл": 70,
    "йошкар-ола": 53,
    "стерлитамак": 81,
    "кострома": 58,
    "мурманск": 65,
    "новороссийск": 69,
    "тамбов": 85,
    "нальчик": 68,
    "нижнекамск": 67,
    "таганрог": 84,
    "благовещенск": 34,
    "петрозаводск": 71,
    "комсомольск-на-амуре": 57,
    "великий новгород": 39,
    "энгельс": 43,
    "братск": 34,
    "шахты": 76,
    "сыктывкар": 83,
    "ангарск": 9,
    "старый оскол": 81,
    "дзержинск": 40,
    "псков": 73,
    "орск": 70,
    "армавир": 10,
    "абакан": 1,
    "южно-сахалинск": 100,
    "балаково": 32,
    "бийск": 34,
    "уссурийск": 95,
    "норильск": 68,
    "прокопьевск": 72,
    "рыбинск": 74,
    "альметьевск": 6,
    "волгодонск": 40,
    "петропавловск-камчатский": 71,
    "хасавюрт": 49,
    "новочеркасск": 69,
    "каменск-уральский": 55,
    "сызрань": 84,
    "златоуст": 52,
    "северодвинск": 75,
    "керчь": 56,
    "миасс": 32,
    "салават": 73,
    "копейск": 58,
    "пятигорск": 73,
    "майкоп": 61,
    "нефтекамск": 67,
    "находка": 68,
    "каспийск": 55,
    "обнинск": 69,
    "березники": 33,
    "кызыл": 59,
    "дербент": 40,
    "назрань": 67,
    "нефтеюганск": 68,
    "ковров": 58,
    "кисловодск": 56,
    "батайск": 32,
    "ессентуки": 43,
    "рубцовск": 74,
    "новочебоксарск": 29,
    "октябрьский": 67,
    "новомосковск": 69,
    "михайловск": 62,
    "ханты-мансийск": 49,
    "невинномысск": 68,
    "черкесск": 30,
    "новый уренгой": 68,
    "первоуральск": 71,
    "артём": 11,
    "димитровград": 40,
    "евпатория": 43,
    "северск": 75,
    "ноябрьск": 68,
    "камышин": 55,
    "элиста": 43,
    "муром": 65,
    "арзамас": 10,
    "бердск": 33,
    "новошахтинск": 70,
    "удалёнка": 0,
    "удаленка": 0,
    "remote": 0,
    "дистанционно": 0
}

def normalize_city(city):
    """Нормализует название города (регистр, точки)"""
    if not city:
        return None
    
    city_lower = str(city).strip().lower()
    
    # Убираем точки в конце
    if city_lower.endswith('.'):
        city_lower = city_lower[:-1]
    
    # Проверяем точное совпадение
    if city_lower in CITY_TO_ID:
        return city_lower
    
    # Проверяем частичные совпадения
    for dict_city in CITY_TO_ID.keys():
        if city_lower in dict_city or dict_city in city_lower:
            return dict_city
    
    # Попробуем найти город по алиасам
    aliases = {
        "спб": "санкт-петербург",
        "питер": "санкт-петербург",
        "нск": "новосибирск",
        "екб": "екатеринбург",
        "тюмень": "тюмень",
        "владик": "владивосток",
        "н.новгород": "нижний новгород",
        "нижний": "нижний новгород",
        "ростов": "ростов-на-дону",
        "удаленно": "удалёнка",
        "из дома": "удалёнка"
    }
    
    if city_lower in aliases:
        return aliases[city_lower]
    
    return None

def normalize_direction(direction_input):
    """Конвертирует направление из столбца 'направление' в значение из столбца C"""
    if not direction_input:
        return None
    
    direction_lower = str(direction_input).strip().lower()
    
    # Проверяем точное совпадение
    if direction_lower in DIRECTION_MAP:
        return DIRECTION_MAP[direction_lower]
    
    # Проверяем частичные совпадения
    for rus_name, eng_code in DIRECTION_MAP.items():
        if direction_lower in rus_name or rus_name in direction_lower:
            return eng_code
    
    return None

def parse_hh_vacancies(direction_input, city_input, salary_input):
    """Парсит вакансии с hh.ru для ЛЮБОГО города"""
    # Нормализуем направление
    direction_key = normalize_direction(direction_input)
    if not direction_key:
        print(f"Ошибка: направление '{direction_input}' не распознано")
        return []
    
    # Нормализуем город
    city_normalized = normalize_city(city_input)
    if not city_normalized:
        print(f"Ошибка: город '{city_input}' не найден в базе")
        return []
    
    # Получаем ID города
    area = CITY_TO_ID.get(city_normalized)
    if area is None:
        print(f"Ошибка: для города '{city_normalized}' нет ID")
        return []
    
    print(f"Парсим: направление={direction_key}, город={city_normalized} (ID={area}), зарплата={salary_input}")
    
    # Получаем поисковый запрос
    search_query = get_search_query(direction_key)
    
    # Формируем URL для hh.ru
    url = "https://hh.ru/search/vacancy"
    params = {
        'text': search_query,
        'area': area,
        'experience': 'noExperience',  # Junior без опыта
        'employment': 'full',  # Полная занятость
        'items_on_page': '20',
        'search_period': '7',  # За последние 7 дней
        'page': '0'
    }
    
    # Добавляем зарплату если указана
    if salary_input and str(salary_input).strip():
        try:
            salary_num = int(str(salary_input).strip())
            params['salary'] = salary_num
            params['only_with_salary'] = 'true'  # Только с указанной зарплатой
        except:
            pass
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7'
    }
    
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        links = []
        
        # Способ 1: Через data-qa атрибут (новый дизайн hh.ru)
        vacancy_links = soup.select('a[data-qa="serp-item__title"]')
        
        for link in vacancy_links[:10]:  # Берём первые 10
            href = link.get('href', '')
            if href and '/vacancy/' in href:
                # Очищаем URL от параметров отслеживания
                clean_url = href.split('?')[0]
                if clean_url not in links:
                    links.append(clean_url)
            
            if len(links) >= 5:
                break
        
        # Способ 2: Через обычные ссылки (старый дизайн)
        if len(links) < 5:
            all_links = soup.find_all('a', href=True)
            for link in all_links:
                href = link['href']
                if '/vacancy/' in href and 'hh.ru' in href:
                    clean_url = href.split('?')[0]
                    if clean_url not in links:
                        links.append(clean_url)
                
                if len(links) >= 5:
                    break
        
        print(f"Найдено вакансий: {len(links)}")
        return links[:5]  # Возвращаем максимум 5
        
    except Exception as e:
        print(f"Ошибка парсинга hh.ru: {e}")
        return []

def get_search_query(direction_key):
    """Возвращает поисковый запрос для hh.ru"""
    return SEARCH_QUERIES.get(direction_key, "Junior разработчик")

def parse_hh_for_sheets(direction, city, salary):
    """Парсит вакансии и возвращает структурированные данные"""
    vacancies = parse_hh_vacancies(direction, city, salary)
    
    return {
        "success": len(vacancies) > 0,
        "vacancies": vacancies,  # Список ссылок
        "count": len(vacancies),
        "query": {
            "direction": direction,
            "city": city,
            "salary": salary
        }
    }

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        """Принимает POST запрос от Google Apps Script"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            
            # Получаем данные из Google Sheets
            direction = data.get('direction', '')
            city = data.get('city', '')
            salary = data.get('salary', '')
            row_number = data.get('row', 1)
            
            print(f"Запрос от Google Sheets: строка {row_number}, {direction}, {city}, {salary}")
            
            # Парсим вакансии
            result = parse_hh_for_sheets(direction, city, salary)
            
            # Форматируем для столбца M (одна ячейка, каждая ссылка с новой строки)
            if result['success']:
                m_column_value = ""
                for i, url in enumerate(result['vacancies'], 1):
                    m_column_value += f"{i}. {url}\n"
                result['m_column'] = m_column_value.strip()
                result['message'] = f"Найдено {result['count']} вакансий"
            else:
                result['m_column'] = "Вакансии не найдены"
                result['message'] = "По вашему запросу вакансий не найдено"
            
            # Возвращаем JSON
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = json.dumps(result, ensure_ascii=False, indent=2)
            self.wfile.write(response.encode('utf-8'))
            
        except Exception as e:
            print(f"Ошибка обработки запроса: {e}")
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = json.dumps({
                "success": False,
                "error": str(e),
                "m_column": f"Ошибка парсера: {e}"
            }, ensure_ascii=False)
            self.wfile.write(error_response.encode('utf-8'))
    
    def do_GET(self):
        """Для ручного тестирования в браузере"""
        from urllib.parse import urlparse, parse_qs
        
        parsed = urlparse(self.path)
        query_params = parse_qs(parsed.query)
        
        if self.path == '/':
            # Главная страница
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            cities_list = "\n".join([f"<li>{city} (ID: {id})</li>" for city, id in list(CITY_TO_ID.items())[:20]])
            
            html = f"""
            <html>
            <head><title>Парсер HH.ru для любого города</title></head>
            <body>
            <h1>Парсер HH.ru для IT Карьерник</h1>
            <p>Используйте POST запрос от Google Apps Script или GET для теста:</p>
            
            <h3>Пример GET запроса:</h3>
            <pre>
            /api?direction=Python / Backend&city=Екатеринбург&salary=60000
            </pre>
            
            <h3>Тестовые ссылки:</h3>
            <ul>
                <li><a href="/api?direction=Python / Backend&city=Екатеринбург">Python, Екатеринбург</a></li>
                <li><a href="/api?direction=JavaScript / Frontend&city=Казань">Frontend, Казань</a></li>
                <li><a href="/api?direction=QA / Тестирование&city=Новосибирск">QA, Новосибирск</a></li>
                <li><a href="/api?direction=DevOps&city=Удалёнка">DevOps, Удалёнка</a></li>
            </ul>
            
            <h3>Поддерживаемые города (первые 20):</h3>
            <ul>{cities_list}</ul>
            
            <p>Всего городов в базе: {len(CITY_TO_ID)}</p>
            </body>
            </html>
            """
            self.wfile.write(html.encode('utf-8'))
            return
        
        elif self.path.startswith('/api'):
            # GET запрос для тестирования
            direction = query_params.get('direction', [''])[0]
            city = query_params.get('city', [''])[0]
            salary = query_params.get('salary', [''])[0]
            
            if not direction or not city:
                self.send_response(200)
                self.send_header('Content-type', 'text/plain; charset=utf-8')
                self.end_headers()
                self.wfile.write("Укажите direction и city параметры".encode('utf-8'))
                return
            
            result = parse_hh_for_sheets(direction, city, salary)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            
            response = json.dumps(result, ensure_ascii=False, indent=2)
            self.wfile.write(response.encode('utf-8'))
            return
    
    def do_OPTIONS(self):
        """Для CORS preflight запросов"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
