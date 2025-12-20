def handler(event, context):
    # Простейший ответ
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'text/plain; charset=utf-8'
        },
        'body': 'Hello World!'
    }
