from flask import Flask, render_template, jsonify
from datetime import datetime, timedelta
import sqlite3

app = Flask(__name__)

# --- VERİTABANI AYARLARI ---
def veritabani_hazirla():
    conn = sqlite3.connect('veritabani.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS durum (
            id INTEGER PRIMARY KEY,
            total_gifts INTEGER,
            next_box_to_open INTEGER,
            last_claim_time TEXT
        )
    ''')
    cursor.execute('SELECT COUNT(*) FROM durum')
    if cursor.fetchone()[0] == 0:
        # Başlangıçta zamanı çok eski bir tarihe ayarlıyoruz ki ilk kutu hemen açılabilsin
        cursor.execute('INSERT INTO durum (id, total_gifts, next_box_to_open, last_claim_time) VALUES (1, 0, 1, "2000-01-01 00:00:00.000000")')
    
    conn.commit()
    conn.close()

def veriyi_getir():
    conn = sqlite3.connect('veritabani.db')
    cursor = conn.cursor()
    cursor.execute('SELECT total_gifts, next_box_to_open, last_claim_time FROM durum WHERE id = 1')
    row = cursor.fetchone()
    conn.close()
    
    # Zaman formatını güvenli bir şekilde dönüştür
    last_time = None
    if row[2]:
        try:
            last_time = datetime.strptime(row[2], '%Y-%m-%d %H:%M:%S.%f')
        except ValueError:
            last_time = datetime.strptime(row[2], '%Y-%m-%d %H:%M:%S')

    return {
        "total_gifts": row[0],
        "next_box_to_open": row[1],
        "last_claim_time": last_time
    }

def veriyi_guncelle(total, next_box, last_time):
    conn = sqlite3.connect('veritabani.db')
    cursor = conn.cursor()
    # last_time nesnesini string olarak kaydet
    cursor.execute('''
        UPDATE durum 
        SET total_gifts = ?, next_box_to_open = ?, last_claim_time = ? 
        WHERE id = 1
    ''', (total, next_box, last_time.strftime('%Y-%m-%d %H:%M:%S.%f')))
    conn.commit()
    conn.close()

veritabani_hazirla()

@app.route('/')
def index():
    current_data = veriyi_getir()

    remaining_seconds = 0
    if current_data["last_claim_time"]:
    
        next_available_time = current_data["last_claim_time"] + timedelta(seconds=1)
        now = datetime.now()
        if now < next_available_time:
            remaining_seconds = int((next_available_time - now).total_seconds())

    return render_template('index.html', 
                           count=current_data["total_gifts"], 
                           next_box=current_data["next_box_to_open"],
                           remaining_seconds=remaining_seconds)

@app.route('/add_gift/<int:box_id>', methods=['POST'])
def add_gift(box_id):
    now = datetime.now()
    current_data = veriyi_getir()
    
    if box_id != current_data["next_box_to_open"]:
        return jsonify({
            'error': f'Yanlış kutu! Sıradaki: {current_data["next_box_to_open"]}',
            'can_claim': False
        }), 400

    if current_data["last_claim_time"]:
        next_available_time = current_data["last_claim_time"] + timedelta(seconds=1)
        if now < next_available_time:
            remaining = next_available_time - now
            return jsonify({
                'error': 'Henüz zamanı gelmedi!',
                'remaining_seconds': int(remaining.total_seconds()),
                'can_claim': False
            }), 403

    yeni_toplam = current_data["total_gifts"] + 1
    yeni_kutu = current_data["next_box_to_open"] + 1
    
    veriyi_guncelle(yeni_toplam, yeni_kutu, now)
    
    return jsonify({
        'new_count': yeni_toplam,
        'next_box': yeni_kutu,
        'can_claim': True,
        'next_in': 1, 
        'is_finished': yeni_kutu > 22
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)