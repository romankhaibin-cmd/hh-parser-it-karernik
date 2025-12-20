# vercel-python @ 3.12
def handler(request):
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'text/plain; charset=utf-8'
        },
        'body': '✅ HH Parser API работает!'
    }
