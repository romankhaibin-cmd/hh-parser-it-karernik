from http.server import BaseHTTPRequestHandler
import json
import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urlparse, parse_qs

# Направления из таблицы
DIRECTION_MAP = {
    "python / backend": {
        "code": "backend",
        "query": "Python разработчик OR Backend разработчик",
        "keywords": ["python", "бэкенд", "backend", "django", "flask", "fastapi"]
    },
    "javascript / frontend": {
        "code": "frontend",
        "query": "JavaScript разработчик OR Frontend разработчик OR React разработчик",
        "keywords": ["javascript", "фронтенд", "frontend", "react", "vue", "angular", "js"]
    },
    "qa / тестирование": {
        "code": "qa",
        "query": "QA инженер OR Тестировщик",
        "keywords": ["qa", "тестировщик", "тестирование", "тестер"]
    },
    "devops": {
        "code": "devops",
        "query": "DevOps инженер",
        "keywords": ["devops", "docker", "kubernetes", "ci/cd"]
    },
    "1с-разработка": {
        "code": "1c",
        "query": "1С программист OR 1С разработчик",
        "keywords": ["1с", "1c", "1с-программист"]
    },
    "аналитика / data": {
        "code": "data",
        "query": "Data Analyst OR Аналитик данных",
        "keywords": ["аналитик", "data", "analyst", "анализ данных"]
    },
    "mobile (android/ios)": {
        "code": "mobile",
        "query": "Android разработчик OR iOS разработчик OR Mobile разработчик",
        "keywords": ["android", "ios", "mobile", "мобильный", "андроид"]
    }
}

# ВСЕ ГОРОДА HH.RU С ИХ ID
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

# Алиасы городов
CITY_ALIASES = {
    "спб": "санкт-петербург",
    "питер": "санкт-петербург",
    "нск": "новосибирск",
    "екб": "екатеринбург",
    "н.новгород": "нижний новгород",
    "нижний": "нижний новгород",
    "ростов": "ростов-на-дону",
    "удаленно": "удалёнка",
    "из дома": "удалёнка"
}

def normalize_city(city_input):
    """Нормализует город для поиска"""
    if not city_input:
        return None
    
    city = str(city_input).strip().lower()
    
    # Убираем точки
    if city.endswith('.'):
        city = city[:-1]
    
    # Проверяем алиасы
    if city in CITY_ALIASES:
        return CITY_ALIASES[city]
    
    # Проверяем точное совпадение
    if city in CITY_TO_ID:
        return city
    
    # Проверяем частичные совпадения
    for dict_city in CITY_TO_ID:
        if city in dict_city or dict_city in city:
            return dict_city
    
    return None

def get_direction_config(direction_input):
    """Получает конфигурацию для направления"""
    if not direction_input:
        return None
    
    direction_lower = str(direction_input).strip().lower()
    
    # Ищем точное или частичное совпадение
    for dir_name, config in DIRECTION_MAP.items():
        if direction_lower in dir_name.lower() or dir_name.lower() in direction_lower:
            return config
    
    return None

def parse_hh_vacancies(direction_input, city_input, salary_input):
    """Парсит вакансии с hh.ru"""
    # Получаем конфигурацию направления
    direction_config = get_direction_config(direction_input)
    if not direction_config:
        return []
    
    # Нормализуем город
    city_normalized = normalize_city(city_input)
    if not city_normalized:
        return []
    
    # ID города
    area = CITY_TO_ID.get(city_normalized)
    if area is None:
        return []
    
    print(f"🔍 Поиск: {direction_config['code']} в {city_normalized}, зарплата от {salary_input}")
    
    # Параметры запроса
    url = "https://hh.ru/search/vacancy"
    params = {
        'text': direction_config['query'],
        'area': area,
        'experience': 'noExperience',
        'employment': 'full',
        'items_on_page': '100',
        'search_period': '3',
        'page': '0'
    }
    
    # Фильтр по зарплате
    if salary_input and str(salary_input).strip():
        try:
            salary_num = int(str(salary_input).strip())
            params['salary'] = salary_num
            params['only_with_salary'] = 'true'
        except:
            pass
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
    }
    
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=20)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        vacancies = []
        
        # Ищем все ссылки на вакансии
        vacancy_links = soup.select('a[data-qa="serp-item__title"]')
        
        for link in vacancy_links[:30]:  # Первые 30
            href = link.get('href', '')
            if not href or '/vacancy/' not in href:
                continue
            
            clean_url = href.split('?')[0]
            
            # Получаем заголовок
            title = link.get_text(strip=True)
            
            # Проверяем релевантность по ключевым словам
            title_lower = title.lower()
            keywords = direction_config['keywords']
            is_relevant = any(keyword in title_lower for keyword in keywords)
            
            if not is_relevant:
                continue
            
            # Добавляем вакансию
            vacancies.append(clean_url)
            
            if len(vacancies) >= 5:
                break
        
        print(f"✅ Найдено: {len(vacancies)} вакансий")
        return vacancies
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return []

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Обработчик GET запросов"""
        parsed = urlparse(self.path)
        query_params = parse_qs(parsed.query)
        
        if self.path == '/':
            # Главная страница
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            # Список направлений
            directions_list = ""
            for direction in DIRECTION_MAP.keys():
                directions_list += f"<li>{direction}</li>"
            
            # Примеры городов
            cities_sample = list(CITY_TO_ID.keys())[:20]
            cities_list = ""
            for city in cities_sample:
                cities_list += f"<li>{city}</li>"
            
            html = f"""
            <html>
            <head><title>Парсер HH.ru</title></head>
            <body>
                <h1>Парсер HH.ru для всех направлений</h1>
                <p>Используйте: /api?direction=НАПРАВЛЕНИЕ&city=ГОРОД&salary=ЗАРПЛАТА</p>
                
                <h3>Направления:</h3>
                <ul>{directions_list}</ul>
                
                <h3>Примеры городов:</h3>
                <ul>{cities_list}</ul>
                <p>и еще {len(CITY_TO_ID)-20} других городов...</p>
                
                <h3>Примеры запросов:</h3>
                <ul>
                    <li><a href="/api?direction=Python / Backend&city=Москва&salary=80000">Python в Москве от 80000</a></li>
                    <li><a href="/api?direction=1С-разработка&city=Екатеринбург&salary=60000">1С в Екатеринбурге от 60000</a></li>
                    <li><a href="/api?direction=QA / Тестирование&city=Удалёнка">QA удалённо</a></li>
                </ul>
            </body>
            </html>
            """
            self.wfile.write(html.encode('utf-8'))
            return
        
        elif self.path.startswith('/api'):
            # API запрос
            direction = query_params.get('direction', [''])[0]
            city = query_params.get('city', [''])[0]
            salary = query_params.get('salary', [''])[0]
            
            if not direction or not city:
                self.send_response(200)
                self.send_header('Content-type', 'text/plain; charset=utf-8')
                self.end_headers()
                self.wfile.write("Ошибка: укажите direction и city".encode('utf-8'))
                return
            
            # Парсим вакансии
            vacancies = parse_hh_vacancies(direction, city, salary)
            
            # Форматируем для одной ячейки
            if vacancies:
                result = ""
                for i, url in enumerate(vacancies, 1):
                    result += f"{i}. {url}\n"
                result = result.strip()
            else:
                result = "Вакансии не найдены"
            
            # Возвращаем результат
            self.send_response(200)
            self.send_header('Content-type', 'text/plain; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            self.wfile.write(result.encode('utf-8'))
            return
    
    def do_POST(self):
        """Для Google Apps Script"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            
            direction = data.get('direction', '')
            city = data.get('city', '')
            salary = data.get('salary', '')
            
            # Парсим вакансии
            vacancies = parse_hh_vacancies(direction, city, salary)
            
            # Форматируем для одной ячейки
            if vacancies:
                result = ""
                for i, url in enumerate(vacancies, 1):
                    result += f"{i}. {url}\n"
                result = result.strip()
            else:
                result = "Вакансии не найдены"
            
            # Возвращаем JSON
            response = {
                "success": len(vacancies) > 0,
                "m_column": result,
                "count": len(vacancies),
                "direction": direction,
                "city": city,
                "salary": salary
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            
        except Exception as e:
            error_response = {
                "success": False,
                "m_column": f"Ошибка: {str(e)}",
                "error": str(e)
            }
            
            self.send_response(500)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            
            self.wfile.write(json.dumps(error_response, ensure_ascii=False).encode('utf-8'))
