def handler(request):
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'text/plain; charset=utf-8'
        },
        'body': '✅ API is working! Test successful.'
    }
