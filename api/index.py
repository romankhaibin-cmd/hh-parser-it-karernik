from http.server import BaseHTTPRequestHandler
import json
import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urlparse, parse_qs

# Карта направлений: русское название → значение в столбца C → поисковый запрос
DIRECTION_CONFIG = {
    "python / backend": {
        "code": "backend",
        "query": "Python разработчик OR Backend разработчик",
        "keywords": ["python", "backend", "django", "flask", "fastapi"]
    },
    "javascript / frontend": {
        "code": "frontend",  
        "query": "JavaScript разработчик OR Frontend разработчик OR React разработчик",
        "keywords": ["javascript", "frontend", "react", "vue", "angular"]
    },
    "qa / тестирование": {
        "code": "qa",
        "query": "QA инженер OR Тестировщик",
        "keywords": ["qa", "тестировщик", "тестирование"]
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
        "keywords": ["android", "ios", "mobile", "мобильный"]
    }
}

# ID городов hh.ru (сокращенный список для примера, можно расширить)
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
    "удалёнка": 0,
    "удаленка": 0,
    "remote": 0,
    "дистанционно": 0
}

# Алиасы для городов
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
    """Нормализует название города"""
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
    
    # Проверяем частичное совпадение
    for dict_city in CITY_TO_ID:
        if city in dict_city or dict_city in city:
            return dict_city
    
    return None

def normalize_direction(direction_input):
    """Конвертирует направление из столбца 'направление' в конфиг"""
    if not direction_input:
        return None
    
    direction_lower = str(direction_input).strip().lower()
    
    # Проверяем точное совпадение
    if direction_lower in DIRECTION_CONFIG:
        return DIRECTION_CONFIG[direction_lower]
    
    # Проверяем частичные совпадения
    for rus_name, config in DIRECTION_CONFIG.items():
        if direction_lower in rus_name or rus_name in direction_lower:
            return config
    
    return None

def extract_city_from_address(address_text, requested_city):
    """Извлекает город из адреса и сравнивает с запрошенным"""
    if not address_text:
        return False
    
    address_lower = address_text.lower()
    requested_lower = requested_city.lower()
    
    # Проверяем прямое вхождение
    if requested_lower in address_lower:
        return True
    
    # Проверяем алиасы
    if requested_lower in CITY_ALIASES:
        alias_city = CITY_ALIASES[requested_lower]
        if alias_city in address_lower:
            return True
    
    return False

def check_work_format_and_city(soup, requested_city):
    """Проверяет формат работы и соответствие города"""
    try:
        # Ищем формат работы
        work_format_tags = soup.find_all(attrs={"data-qa": re.compile(r".*workFormat.*", re.I)})
        work_format_text = ""
        
        for tag in work_format_tags:
            text = tag.get_text(strip=True, separator=' ')
            if text:
                work_format_text = text.lower()
                break
        
        # Если не нашли через data-qa, ищем по тексту
        if not work_format_text:
            work_format_divs = soup.find_all(text=re.compile(r'формат работы', re.I))
            for div in work_format_divs:
                if hasattr(div, 'parent'):
                    work_format_text = div.parent.get_text(strip=True, separator=' ').lower()
                    break
        
        # Проверяем удалёнку
        remote_keywords = ["удалённо", "удаленка", "remote", "дистанционно", "из дома"]
        is_remote = any(keyword in work_format_text for keyword in remote_keywords)
        
        # Если указана удалёнка, но запрошен конкретный город - не подходит
        if is_remote and requested_city not in ["удалёнка", "удаленка", "remote", "дистанционно"]:
            return False
        
        # Если не удалёнка, проверяем адрес
        if not is_remote and requested_city not in ["удалёнка", "удаленка", "remote", "дистанционно"]:
            # Ищем адрес
            address_tags = soup.find_all(attrs={"data-qa": re.compile(r".*address.*", re.I)})
            address_text = ""
            
            for tag in address_tags:
                text = tag.get_text(strip=True, separator=' ')
                if text:
                    address_text = text
                    break
            
            # Если не нашли через data-qa, ищем по тексту
            if not address_text:
                address_divs = soup.find_all(text=re.compile(r'где предстоит работать|адрес|место работы', re.I))
                for div in address_divs:
                    if hasattr(div, 'parent'):
                        address_text = div.parent.get_text(strip=True, separator=' ')
                        break
            
            # Проверяем соответствие города
            if address_text:
                return extract_city_from_address(address_text, requested_city)
            else:
                # Если адрес не найден, но и не удалёнка - считаем что подходит
                return True
        
        return True
        
    except Exception as e:
        print(f"Ошибка проверки формата работы: {e}")
        return True  # В случае ошибки считаем что подходит

def check_salary(soup, min_salary):
    """Проверяет, что зарплата не меньше указанной"""
    if not min_salary:
        return True
    
    try:
        salary_int = int(str(min_salary).strip())
    except:
        return True
    
    # Ищем зарплату
    salary_tags = soup.find_all(attrs={"data-qa": re.compile(r".*salary.*", re.I)})
    salary_text = ""
    
    for tag in salary_tags:
        text = tag.get_text(strip=True)
        if text:
            salary_text = text
            break
    
    if not salary_text:
        salary_divs = soup.find_all(text=re.compile(r'з\/п|зарплата|оклад', re.I))
        for div in salary_divs:
            if hasattr(div, 'parent'):
                salary_text = div.parent.get_text(strip=True)
                break
    
    # Парсим зарплату из текста
    if salary_text:
        # Ищем числа в тексте
        numbers = re.findall(r'(\d+[\s\d]*)\s*[₽рrub]', salary_text.lower())
        if numbers:
            for num_str in numbers:
                try:
                    # Убираем пробелы (например: "80 000")
                    num_clean = num_str.replace(' ', '')
                    salary_found = int(num_clean)
                    
                    # Проверяем, что зарплата не меньше указанной
                    if salary_found >= salary_int:
                        return True
                except:
                    continue
    
    return False  # Зарплата не найдена или меньше указанной

def check_direction_relevance(soup, direction_config):
    """Проверяет релевантность вакансии направлению"""
    if not direction_config:
        return True
    
    try:
        # Получаем заголовок и описание вакансии
        title_tag = soup.find('h1')
        title = title_tag.get_text(strip=True).lower() if title_tag else ""
        
        description_tag = soup.find(attrs={"data-qa": "vacancy-description"})
        description = description_tag.get_text(strip=True).lower() if description_tag else ""
        
        full_text = f"{title} {description}"
        
        # Проверяем ключевые слова для направления
        keywords = direction_config.get("keywords", [])
        for keyword in keywords:
            if keyword.lower() in full_text:
                return True
        
        return False
        
    except Exception as e:
        print(f"Ошибка проверки релевантности: {e}")
        return True  # В случае ошибки считаем что подходит

def parse_vacancy_details(vacancy_url, direction_config, requested_city, min_salary):
    """Парсит детали вакансии и проверяет фильтры"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
        }
        
        resp = requests.get(vacancy_url, headers=headers, timeout=10)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # Проверяем все фильтры
        if not check_work_format_and_city(soup, requested_city):
            print(f"❌ Отфильтровано: не соответствует формату работы/городу - {vacancy_url}")
            return None
        
        if min_salary and not check_salary(soup, min_salary):
            print(f"❌ Отфильтровано: зарплата ниже {min_salary} - {vacancy_url}")
            return None
        
        if not check_direction_relevance(soup, direction_config):
            print(f"❌ Отфильтровано: не соответствует направлению - {vacancy_url}")
            return None
        
        return vacancy_url
        
    except Exception as e:
        print(f"Ошибка парсинга вакансии {vacancy_url}: {e}")
        return None

def parse_hh_vacancies(direction_input, city_input, salary_input):
    """Парсит вакансии с hh.ru со всеми фильтрами"""
    # Нормализуем направление
    direction_config = normalize_direction(direction_input)
    if not direction_config:
        print(f"❌ Ошибка: направление '{direction_input}' не распознано")
        return []
    
    # Нормализуем город
    city_normalized = normalize_city(city_input)
    if not city_normalized:
        print(f"❌ Ошибка: город '{city_input}' не найден")
        return []
    
    # Получаем ID города
    area = CITY_TO_ID.get(city_normalized)
    if area is None:
        print(f"❌ Ошибка: для города '{city_normalized}' нет ID")
        return []
    
    print(f"🔍 Парсим: {direction_config['code']}, город: {city_normalized}, мин. зарплата: {salary_input}")
    
    # Формируем URL для hh.ru
    url = "https://hh.ru/search/vacancy"
    params = {
        'text': direction_config['query'],
        'area': area,
        'experience': 'noExperience',  # Junior без опыта
        'employment': 'full',  # Полная занятость
        'items_on_page': '50',  # Больше вакансий для фильтрации
        'search_period': '30',  # За последние 30 дней
        'page': '0'
    }
    
    # Добавляем зарплату если указана
    if salary_input and str(salary_input).strip():
        try:
            salary_num = int(str(salary_input).strip())
            params['salary'] = salary_num
            params['only_with_salary'] = 'false'  # Смотрим и без зарплаты тоже
        except:
            pass
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7'
    }
    
    try:
        print(f"📡 Запрос к hh.ru: {url}")
        resp = requests.get(url, params=params, headers=headers, timeout=20)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.text, 'html.parser')
        all_links = []
        
        # Собираем ВСЕ ссылки на вакансии
        vacancy_links = soup.select('a[data-qa="serp-item__title"]')
        for link in vacancy_links:
            href = link.get('href', '')
            if href and '/vacancy/' in href:
                clean_url = href.split('?')[0]
                if clean_url not in all_links:
                    all_links.append(clean_url)
        
        # Дополнительный поиск ссылок
        if len(all_links) < 20:
            all_a_tags = soup.find_all('a', href=True)
            for tag in all_a_tags:
                href = tag['href']
                if '/vacancy/' in href and 'hh.ru' in href:
                    clean_url = href.split('?')[0]
                    if clean_url not in all_links:
                        all_links.append(clean_url)
        
        print(f"📊 Найдено ссылок: {len(all_links)}")
        
        # Фильтруем вакансии
        filtered_vacancies = []
        for i, vacancy_url in enumerate(all_links[:30]):  # Проверяем первые 30
            print(f"  Проверяем вакансию {i+1}/{min(30, len(all_links))}: {vacancy_url[-15:]}")
            
            valid_vacancy = parse_vacancy_details(
                vacancy_url, 
                direction_config, 
                city_normalized,
                salary_input
            )
            
            if valid_vacancy:
                filtered_vacancies.append(valid_vacancy)
                print(f"  ✅ Подходит")
            
            if len(filtered_vacancies) >= 5:
                break
        
        print(f"🎯 Отфильтровано вакансий: {len(filtered_vacancies)}")
        return filtered_vacancies[:5]  # Возвращаем максимум 5
        
    except Exception as e:
        print(f"❌ Ошибка парсинга hh.ru: {e}")
        return []

def parse_hh_for_sheets(direction, city, salary):
    """Парсит вакансии и возвращает структурированные данные"""
    vacancies = parse_hh_vacancies(direction, city, salary)
    
    # Форматируем для одной ячейки Google Sheets
    if vacancies:
        m_column_value = "\n".join([f"{i+1}. {url}" for i, url in enumerate(vacancies)])
        message = f"Найдено {len(vacancies)} вакансий"
    else:
        m_column_value = "Вакансии не найдены"
        message = "По вашему запросу вакансий не найдено"
    
    return {
        "success": len(vacancies) > 0,
        "vacancies": vacancies,
        "count": len(vacancies),
        "m_column": m_column_value,  # Готово для столбца M
        "message": message,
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
            
            print(f"\n" + "="*60)
            print(f"📨 Запрос от Google Sheets (строка {row_number}):")
            print(f"   Направление: {direction}")
            print(f"   Город: {city}")
            print(f"   Зарплата: {salary}")
            print("="*60)
            
            # Парсим вакансии
            result = parse_hh_for_sheets(direction, city, salary)
            
            # Возвращаем JSON
            self.send_response(200)
            self.send_header('Content-type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = json.dumps(result, ensure_ascii=False, indent=2)
            self.wfile.write(response.encode('utf-8'))
            
            print(f"📤 Ответ отправлен: {result['count']} вакансий")
            
        except Exception as e:
            print(f"❌ Ошибка обработки запроса: {e}")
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
        """Для ручного тестирования"""
        parsed = urlparse(self.path)
        query_params = parse_qs(parsed.query)
        
        if self.path == '/':
            # Главная страница
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            html = """
            <html>
            <head>
                <title>Умный парсер HH.ru с фильтрами</title>
                <style>
                    body { font-family: Arial; margin: 40px; }
                    .test { background: #f5f5f5; padding: 20px; margin: 20px 0; }
                    input, select { padding: 8px; margin: 5px; width: 250px; }
                    button { padding: 10px 20px; background: #4CAF50; color: white; border: none; }
                </style>
            </head>
            <body>
                <h1>🤖 Умный парсер HH.ru для Google Sheets</h1>
                
                <div class="test">
                    <h3>📋 Тестовые запросы:</h3>
                    <ul>
                        <li><a href="/api?direction=1С-разработка&city=Москва&salary=60000">1С, Москва, 60000+</a></li>
                        <li><a href="/api?direction=Python / Backend&city=Екатеринбург&salary=80000">Python, Екатеринбург, 80000+</a></li>
                        <li><a href="/api?direction=QA / Тестирование&city=Удалёнка">QA, Удалёнка</a></li>
                    </ul>
                </div>
                
                <div class="test">
                    <h3>🔧 Ручной тест:</h3>
                    <form action="/api" method="get">
                        Направление: 
                        <select name="direction">
                            <option>Python / Backend</option>
                            <option>JavaScript / Frontend</option>
                            <option>QA / Тестирование</option>
                            <option>DevOps</option>
                            <option>1С-разработка</option>
                            <option>Аналитика / Data</option>
                            <option>Mobile (Android/iOS)</option>
                        </select><br>
                        
                        Город: <input type="text" name="city" value="Москва"><br>
                        Мин. зарплата: <input type="number" name="salary" placeholder="80000"><br>
                        
                        <button type="submit">Запустить парсер</button>
                    </form>
                </div>
                
                <h3>🎯 Особенности парсера:</h3>
                <ol>
                    <li>✅ Ссылки в ОДНОЙ ячейке Google Sheets (столбец M)</li>
                    <li>✅ Учитывает направление из столбца C</li>
                    <li>✅ Фильтрует по минимальной зарплате из столбца L</li>
                    <li>✅ Проверяет формат работы (удалёнка/офис)</li>
                    <li>✅ Сверяет адрес работы с указанным городом</li>
                    <li>✅ Только релевантные вакансии по направлению</li>
                </ol>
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
