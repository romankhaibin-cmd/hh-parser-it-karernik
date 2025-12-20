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

# Карта обратного преобразования для удобства
REVERSE_DIRECTION_MAP = {v: k for k, v in DIRECTION_MAP.items()}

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

# ID городов hh.ru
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
    "удаленка": 0
}

def normalize_city(city):
    """Нормализует название города (регистр, точки)"""
    if not city:
        return None
    
    city_lower = str(city).strip().lower()
    
    if city_lower.endswith('.'):
        city_lower = city_lower[:-1]
    
    # Проверяем точное совпадение
    if city_lower in CITY_TO_ID:
        return city_lower
    
    # Проверяем частичные совпадения
    for dict_city in CITY_TO_ID.keys():
        if city_lower in dict_city or dict_city in city_lower:
            return dict_city
    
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

def get_search_query(direction_key):
    """Возвращает поисковый запрос для hh.ru"""
    return SEARCH_QUERIES.get(direction_key, "Junior разработчик")

def parse_hh_vacancies(direction_input, city_input, salary_input):
    """Парсит вакансии с hh.ru"""
    # Нормализуем направление
    direction_key = normalize_direction(direction_input)
    if not direction_key:
        return []
    
    # Нормализуем город
    city_normalized = normalize_city(city_input)
    if not city_normalized:
        return []
    
    # Получаем ID города
    area = CITY_TO_ID.get(city_normalized)
    if area is None:
        return []
    
    # Получаем поисковый запрос
    search_query = get_search_query(direction_key)
    
    # Формируем URL
    url = "https://hh.ru/search/vacancy"
    params = {
        'text': search_query,
        'area': area,
        'experience': 'noExperience',
        'employment': 'full',
        'items_on_page': '20',
        'search_period': '7',
        'page': '0'
    }
    
    # Добавляем зарплату если указана
    if salary_input and str(salary_input).strip():
        try:
            salary_num = int(str(salary_input).strip())
            params['salary'] = salary_num
        except:
            pass
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
    }
    
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        links = []
        
        # Способ 1: Через data-qa атрибут
        vacancy_links = soup.select('a[data-qa="serp-item__title"]')
        
        for link in vacancy_links[:10]:
            href = link.get('href', '')
            if href and '/vacancy/' in href:
                clean_url = href.split('?')[0]
                if clean_url not in links:
                    links.append(clean_url)
            
            if len(links) >= 5:
                break
        
        # Способ 2: Через обычные ссылки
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
        
        return links[:5]
        
    except Exception as e:
        print(f"Error parsing: {e}")
        return []

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Обработчик GET запросов"""
        if self.path == '/':
            # Главная страница
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            html = '''
            <html>
            <head><title>HH.ru Парсер для IT Карьерник</title></head>
            <body>
            <h1>HH.ru Парсер для IT Карьерник</h1>
            <h3>Используйте URL:</h3>
            <p><code>/api?direction=НАПРАВЛЕНИЕ&city=ГОРОД&salary=ЗАРПЛАТА</code></p>
            
            <h3>Примеры:</h3>
            <ul>
                <li><a href="/api?direction=Python / Backend&city=Москва&salary=80000">Python / Backend, Москва, 80000</a></li>
                <li><a href="/api?direction=JavaScript / Frontend&city=Санкт-Петербург&salary=70000">JavaScript / Frontend, СПб, 70000</a></li>
                <li><a href="/api?direction=QA / Тестирование&city=Екатеринбург&salary=60000">QA / Тестирование, Екатеринбург, 60000</a></li>
            </ul>
            
            <h3>Доступные направления (из Excel):</h3>
            <ul>
                <li>Python / Backend → backend</li>
                <li>JavaScript / Frontend → frontend</li>
                <li>QA / Тестирование → qa</li>
                <li>DevOps → devops</li>
                <li>1С-разработка → 1c</li>
                <li>Аналитика / Data → data</li>
                <li>Mobile (Android/iOS) → mobile</li>
            </ul>
            
            <p><strong>Примечание:</strong> Город можно писать как с большой, так и с маленькой буквы</p>
            </body>
            </html>
            '''
            self.wfile.write(html.encode('utf-8'))
            return
        
        if self.path.startswith('/api'):
            # API запрос
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(self.path)
            query_params = parse_qs(parsed.query)
            
            # Извлекаем параметры
            direction = query_params.get('direction', [''])[0]
            city = query_params.get('city', [''])[0]
            salary = query_params.get('salary', [''])[0]
            
            print(f"API запрос: direction={direction}, city={city}, salary={salary}")
            
            # Валидация
            if not direction:
                self.send_response(200)
                self.send_header('Content-type', 'text/plain; charset=utf-8')
                self.end_headers()
                self.wfile.write("Ошибка: не указано направление (direction)".encode('utf-8'))
                return
            
            if not city:
                self.send_response(200)
                self.send_header('Content-type', 'text/plain; charset=utf-8')
                self.end_headers()
                self.wfile.write("Ошибка: не указан город (city)".encode('utf-8'))
                return
            
            # Проверяем, что направление корректное
            direction_key = normalize_direction(direction)
            if not direction_key:
                valid_directions = list(DIRECTION_MAP.keys())
                self.send_response(200)
                self.send_header('Content-type', 'text/plain; charset=utf-8')
                self.end_headers()
                error_msg = f"Ошибка: неверное направление. Используйте одно из:\n"
                for rus_name, eng_code in DIRECTION_MAP.items():
                    error_msg += f"• {rus_name} (код: {eng_code})\n"
                self.wfile.write(error_msg.encode('utf-8'))
                return
            
            # Парсим вакансии
            vacancies = parse_hh_vacancies(direction, city, salary)
            
            # Форматируем результат
            if not vacancies:
                result = "Вакансии не найдены"
            else:
                result_lines = [f"Найдено вакансий: {len(vacancies)}"]
                for i, url in enumerate(vacancies, 1):
                    result_lines.append(f"{i}. {url}")
                result = "\n".join(result_lines)
            
            self.send_response(200)
            self.send_header('Content-type', 'text/plain; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(result.encode('utf-8'))
            return
        
        # Обработка других путей
        self.send_response(404)
        self.send_header('Content-type', 'text/plain; charset=utf-8')
        self.end_headers()
        self.wfile.write("Страница не найдена".encode('utf-8'))
    
    def do_OPTIONS(self):
        """Обработчик CORS preflight запросов"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
