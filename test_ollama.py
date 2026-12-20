import requests

try:
    r = requests.get('http://localhost:11434/api/tags', timeout=5)
    if r.status_code == 200:
        print('✓ Ollama server is RUNNING!')
        print('✓ Connection to localhost:11434 successful!')
    else:
        print(f'✗ Status: {r.status_code}')
except requests.exceptions.ConnectionError:
    print('✗ Cannot connect to Ollama on localhost:11434')
except Exception as e:
    print(f'✗ Error: {e}')
