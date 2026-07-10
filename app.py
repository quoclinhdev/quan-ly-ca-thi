import os
import json
from datetime import datetime
from flask import Flask, request, render_template, redirect, url_for, jsonify

app = Flask(__name__)
DATA_FILE = 'data.json'
DEFAULT_PRICE = 80000  # 80.000 VNĐ / ca (mặc định)

# ------------------ Đọc / ghi dữ liệu ------------------
def load_data():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                return []
            return json.loads(content)
    except:
        return []

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# ------------------ Routes ------------------
@app.route('/', methods=['GET'])
def index():
    records = load_data()
    records.sort(key=lambda x: x['date'], reverse=True)

    total_sessions = sum(r['sessions'] for r in records)
    total_money = sum(r['money'] for r in records)
    paid_count = sum(1 for r in records if r.get('paid', False))

    today = datetime.now().strftime('%Y-%m-%d')

    return render_template('index.html',
                           records=records,
                           total_sessions=total_sessions,
                           total_money=total_money,
                           paid_count=paid_count,
                           ca_price=DEFAULT_PRICE,
                           today=today)

@app.route('/add', methods=['POST'])
def add_record():
    date = request.form.get('date')
    unit = request.form.get('unit')
    sessions_str = request.form.get('sessions')
    price_str = request.form.get('price_per_session')

    if not date or not unit or not sessions_str or not price_str:
        return redirect(url_for('index'))

    try:
        sessions = int(sessions_str)
        if sessions < 0:
            sessions = 0
    except ValueError:
        sessions = 0

    try:
        price_per_session = int(price_str)
        if price_per_session < 0:
            price_per_session = 0
    except ValueError:
        price_per_session = DEFAULT_PRICE

    money = sessions * price_per_session

    records = load_data()

    # Tìm bản ghi cùng ngày và cùng đơn vị -> cập nhật
    existing = next((r for r in records if r['date'] == date and r['unit'] == unit), None)
    if existing:
        existing['sessions'] = sessions
        existing['price_per_session'] = price_per_session
        existing['money'] = money
        # giữ nguyên trạng thái paid
    else:
        records.append({
            'date': date,
            'unit': unit,
            'sessions': sessions,
            'price_per_session': price_per_session,
            'money': money,
            'paid': False
        })

    save_data(records)
    return redirect(url_for('index'))

@app.route('/delete/<int:index>', methods=['POST'])
def delete_record(index):
    records = load_data()
    if 0 <= index < len(records):
        records.pop(index)
        save_data(records)
    return redirect(url_for('index'))

@app.route('/clear', methods=['POST'])
def clear_all():
    save_data([])
    return redirect(url_for('index'))

@app.route('/toggle_paid/<int:index>', methods=['POST'])
def toggle_paid(index):
    records = load_data()
    if 0 <= index < len(records):
        data = request.get_json()
        if data is not None and 'paid' in data:
            records[index]['paid'] = bool(data['paid'])
            save_data(records)
            return jsonify({'status': 'ok'})
    return jsonify({'status': 'error'}), 400

# ------------------ Chạy ứng dụng ------------------
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)