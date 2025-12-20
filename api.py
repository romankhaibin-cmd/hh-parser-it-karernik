def handler(event, context):
    print("=== SIMPLE HANDLER CALLED ===")
    print("Event:", event)
    
    # Всегда возвращаем успешный ответ
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'text/plain; charset=utf-8'
        },
        'body': '✅ API is working!'
    }
