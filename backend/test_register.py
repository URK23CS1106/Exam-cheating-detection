import sys
sys.path.append(r'D:\ai xam detection')
from backend.app import app

with app.test_client() as c:
    rv = c.post('/api/register', json={'username': 'merline', 'password': 'pass123'})
    print(rv.status_code)
    print(rv.get_data(as_text=True))
