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
        "keywords": ["python", "бэкенд", "backend"]
    },
    "javascript / frontend": {
        "code": "frontend",
        "query": "JavaScript разработчик OR Frontend разработчик",
        "keywords": ["javascript", "фронтенд", "frontend", "react", "vue", "js"]
    },
    "qa / тестирование": {
        "code": "qa",
        "query": "QA инженер OR Тестировщик",
        "keywords": ["qa", "тестировщик", "тестирование"]
    },
    "devops": {
        "code": "devops",
        "query": "DevOps инженер",
        "keywords": ["devops", "docker", "kubernetes"]
    },
    "1с-разработка": {
        "code": "1c",
        "query": "1С программист OR 1С разработчик",
        "keywords": ["1с", "1c", "1с-программист"]
    },
    "аналитика / data": {
        "code": "data",
        "query": "Data Analyst OR Аналитик данных",
        "keywords": ["аналитик", "data", "analyst"]
    },
    "mobile (android/ios)": {
        "code": "mobile",
        "query": "Android разработчик OR iOS разработчик",
        "keywords": ["android", "ios", "mobile", "андроид"]
    }
}

# ВСЕ 170 ГОРОДОВ С ID HH.RU
CITY_TO_ID = {
    "москва": 1,
    "санкт-петербург": 2,
    "екатеринбург": 3,
    "новосибирск": 4,
    "казань": 36,
    "красноярск": 58,
    "нижний новгород": 66,
    "челябинск": 27,
    "уфа": 90,
    "краснодар": 53,
    "самара": 76,
    "ростов-на-дону": 83,
    "омск": 54,
    "воронеж": 89,
    "пермь": 63,
    "волгоград": 28,
    "саратов": 72,
    "тюмень": 91,
    "тольятти": 87,
    "махачкала": 62,
    "барнаул": 12,
    "ижевск": 52,
    "хабаровск": 50,
    "ульяновск": 93,
    "иркутск": 51,
    "владивосток": 38,
    "ярославль": 97,
    "ставрополь": 82,
    "севастополь": 124,
    "набережные челны": 67,
    "томск": 88,
    "балашиха": 1244,
    "кемерово": 56,
    "оренбург": 69,
    "новокузнецк": 22,
    "рязань": 74,
    "чебоксары": 29,
    "калининград": 55,
    "пенза": 71,
    "липецк": 60,
    "киров": 57,
    "астрахань": 11,
    "тула": 92,
    "сочи": 79,
    "улан-удэ": 94,
    "курск": 59,
    "сургут": 84,
    "тверь": 78,
    "магнитогорск": 61,
    "грозный": 49,
    "якутск": 112,
    "брянск": 35,
    "иваново": 52,
    "владимир": 38,
    "чита": 59,
    "симферополь": 77,
    "нижний тагил": 159,
    "калуга": 55,
    "белгород": 33,
    "подольск": 1244,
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
    "мытищи": 1244,
    "кострома": 58,
    "мурманск": 65,
    "новороссийск": 69,
    "химки": 1244,
    "тамбов": 85,
    "нальчик": 68,
    "нижнекамск": 67,
    "таганрог": 84,
    "благовещенск": 34,
    "люберцы": 1244,
    "петрозаводск": 71,
    "комсомольск-на-амуре": 57,
    "королёв": 1244,
    "великий новгород": 39,
    "энгельс": 43,
    "братск": 34,
    "шахты": 76,
    "сыктывкар": 83,
    "ангарск": 9,
    "старый оскол": 81,
    "дзержинск": 40,
    "красногорск": 1244,
    "одинцово": 1244,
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
    "домодедово": 1244,
    "златоуст": 52,
    "северодвинск": 75,
    "керчь": 56,
    "миасс": 32,
    "салават": 73,
    "копейск": 58,
    "электросталь": 1244,
    "пятигорск": 73,
    "щёлково": 1244,
    "майкоп": 61,
    "серпухов": 1244,
    "нефтекамск": 67,
    "находка": 68,
    "каспийск": 55,
    "обнинск": 69,
    "березники": 33,
    "коломна": 1244,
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
    "долгопрудный": 1244,
    "реутов": 1244,
    "раменское": 1244,
    "октябрьский": 67,
    "мурино": 1244,
    "новомосковск": 69,
    "михайловск": 62,
    "ханты-мансийск": 49,
    "невинномысск": 68,
    "черкесск": 30,
    "пушкино": 1244,
    "новый уренгой": 68,
    "первоуральск": 71,
    "жуковский": 1244,
    "видное": 1244,
    "артём": 11,
    "димитровград": 40,
    "евпатория": 43,
    "северск": 75,
    "орехово-зуево": 1244,
    "ноябрьск": 68,
    "камышин": 55,
    "элиста": 43,
    "муром": 65,
    "арзамас": 10,
    "ногинск": 1244,
    "бердск": 33,
    "новошахтинск": 70,
    "удалёнка": 0,
    "удаленка": 0,
    "remote": 0,
    "дистанционно": 0
}

def normalize_city(city_input):
    """Нормализует город для поиска"""
    if not city_input:
        return None
    
    city = str(city_input).strip().lower()
    
    # Убираем точки
    if city.endswith('.'):
        city = city[:-1]
    
    # Алиасы
    aliases = {
        "спб": "санкт-петербург",
        "питер": "санкт-петербург",
        "нск": "новосибирск",
        "екб": "екатеринбург",
        "н.новгород": "нижний новгород",
        "нижний": "нижний новгород",
        "ростов": "ростов-на-дону",
        "удаленно": "удалёнка",
        "remote": "удалёнка",
        "дистанционно": "удалёнка"
    }
    
    if city in aliases:
        return aliases[city]
    
    # Проверяем точное совпадение
    if city in CITY_TO_ID:
        return city
    
    # Проверяем частичные совпадения (без учета дефисов и пробелов)
    city_clean = city.replace('-', ' ').replace('  ', ' ')
    for dict_city in CITY_TO_ID:
        dict_city_clean = dict_city.replace('-', ' ').replace('  ', ' ')
        if (city_clean in dict_city_clean or 
            dict_city_clean in city_clean or
            city in dict_city or 
            dict_city in city):
            return dict_city
    
    return None

def get_direction_config(direction_input):
    """Получает конфигурацию для направления"""
    if not direction_input:
        return None
    
    direction_lower = str(direction_input).strip().lower()
    
    # Ищем точное или частичное совпадение
    for dir_name, config in DIRECTION_MAP.items():
        dir_lower = dir_name.lower()
        if direction_lower in dir_lower or dir_lower in direction_lower:
            return config
    
    return None

def parse_hh_vacancies(direction_input, city_input, salary_input):
    """Парсит 5 вакансий с hh.ru"""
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
    
    # Разные страницы для разных результатов
    vacancies = []
    pages_to_check = 2 if len(vacancies) < 5 else 1
    
    for page in range(pages_to_check):
        # Параметры запроса
        url = "https://hh.ru/search/vacancy"
        params = {
            'text': direction_config['query'],
            'area': area,
            'experience': 'noExperience',
            'items_on_page': '100',
            'search_period': '7',
            'page': str(page)
        }
        
        # Фильтр по зарплате
        if salary_input and str(salary_input).strip():
            try:
                salary_num = int(str(salary_input).strip())
                params['salary'] = salary_num
                params['only_with_salary'] = 'false'
            except:
                pass
        
        # Headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
        }
        
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=30)
            if resp.status_code != 200:
                continue
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Способ 1: через data-qa
            vacancy_links = soup.find_all('a', attrs={'data-qa': 'serp-item__title'})
            
            for link in vacancy_links:
                if len(vacancies) >= 5:
                    break
                    
                href = link.get('href', '')
                if href and '/vacancy/' in href:
                    # Делаем полный URL если нужно
                    if href.startswith('/'):
                        href = f'https://hh.ru{href}'
                    
                    clean_url = href.split('?')[0]
                    
                    # Проверяем уникальность
                    if clean_url not in vacancies:
                        # Проверяем релевантность
                        title = link.get_text(strip=True).lower()
                        keywords = direction_config['keywords']
                        is_relevant = any(keyword in title for keyword in keywords)
                        
                        if is_relevant:
                            vacancies.append(clean_url)
            
            # Способ 2: через классы
            if len(vacancies) < 5:
                all_links = soup.find_all('a', href=True)
                for link in all_links[:100]:
                    if len(vacancies) >= 5:
                        break
                        
                    href = link['href']
                    if '/vacancy/' in href and 'hh.ru' in href:
                        if href.startswith('/'):
                            href = f'https://hh.ru{href}'
                        
                        clean_url = href.split('?')[0]
                        
                        if clean_url not in vacancies:
                            vacancies.append(clean_url)
            
            if len(vacancies) >= 5:
                break
                
        except:
            continue
    
    # Если все еще меньше 5, добавляем похожие вакансии
    if len(vacancies) < 5:
        similar_queries = [
            "разработчик",
            "программист",
            "инженер",
            "специалист"
        ]
        
        for query in similar_queries:
            if len(vacancies) >= 5:
                break
                
            url = "https://hh.ru/search/vacancy"
            params = {
                'text': f"{direction_config['query']} OR {query}",
                'area': area,
                'experience': 'noExperience',
                'items_on_page': '50',
                'search_period': '7',
                'page': '0'
            }
            
            try:
                resp = requests.get(url, params=params, timeout=20)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, 'html.parser')
                    links = soup.find_all('a', attrs={'data-qa': 'serp-item__title'})
                    
                    for link in links:
                        if len(vacancies) >= 5:
                            break
                            
                        href = link.get('href', '')
                        if href and '/vacancy/' in href:
                            if href.startswith('/'):
                                href = f'https://hh.ru{href}'
                            
                            clean_url = href.split('?')[0]
                            if clean_url not in vacancies:
                                vacancies.append(clean_url)
            except:
                continue
    
    return vacancies[:5]  # Всегда возвращаем 5 или меньше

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
            
            html = """
            <html>
            <head><title>Парсер HH.ru</title></head>
            <body>
                <h1>Парсер HH.ru (170 городов)</h1>
                <p>Используйте: /api?direction=НАПРАВЛЕНИЕ&city=ГОРОД&salary=ЗАРПЛАТА</p>
                
                <h3>Примеры:</h3>
                <ul>
                    <li><a href="/api?direction=Python / Backend&city=Москва&salary=80000">Python в Москве</a></li>
                    <li><a href="/api?direction=1С-разработка&city=Екатеринбург&salary=60000">1С в Екатеринбурге</a></li>
                    <li><a href="/api?direction=QA / Тестирование&city=Краснодар">QA в Краснодаре</a></li>
                    <li><a href="/api?direction=JavaScript / Frontend&city=Новосибирск&salary=70000">Frontend в Новосибирске</a></li>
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
                "count": len(vacancies)
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            
        except Exception as e:
            error_response = {
                "success": False,
                "m_column": "Ошибка парсера",
                "error": str(e)
            }
            
            self.send_response(500)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.end_headers()
            
            self.wfile.write(json.dumps(error_response, ensure_ascii=False).encode('utf-8'))
