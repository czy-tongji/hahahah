# -*- coding: utf-8 -*-
"""
交互式公众投诉标注平台 v1.0
- Leaflet 地图 + 情绪标注 + SQLite 存储 + CSV 导出
用法: python crowdmap_app.py
      然后浏览器打开 http://127.0.0.1:5000
"""

from flask import Flask, request, jsonify, render_template, send_file
import sqlite3
import os
import csv
import io
from datetime import datetime

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'crowdmap_data', 'complaints.db')
SECRET_KEY_PATH = os.path.join(BASE_DIR, 'crowdmap_data', 'secret_key.txt')

# ── 生产配置 ──
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
if not os.path.exists(SECRET_KEY_PATH):
    import secrets
    with open(SECRET_KEY_PATH, 'w') as f:
        f.write(secrets.token_hex(32))
with open(SECRET_KEY_PATH) as f:
    app.secret_key = f.read().strip()
app.config['JSON_AS_ASCII'] = False  # 中文正常显示


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS complaints (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            lng         REAL    NOT NULL,
            lat         REAL    NOT NULL,
            emotion     TEXT    NOT NULL,
            category    TEXT    DEFAULT '',
            notes       TEXT    DEFAULT '',
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


init_db()


# ── 情绪配置 ──────────────────────────────────────────────
EMOTIONS = [
    {'id': '愤怒',      'emoji': '\U0001f620', 'color': '#c0392b', 'desc': '对问题感到气愤'},
    {'id': '厌恶',      'emoji': '\U0001f922', 'color': '#e67e22', 'desc': '令人反感、难以忍受'},
    {'id': '不满',      'emoji': '\U0001f61e', 'color': '#f39c12', 'desc': '对现状不满意'},
    {'id': '焦虑',      'emoji': '\U0001f630', 'color': '#e8a317', 'desc': '担心问题恶化'},
    {'id': '烦躁',      'emoji': '\U0001f624', 'color': '#d4872e', 'desc': '被反复困扰'},
    {'id': '无奈',      'emoji': '\U0001fae3', 'color': '#7fb3d8', 'desc': '投诉无果、无能为力'},
    {'id': '恐惧',      'emoji': '\U0001f628', 'color': '#8e44ad', 'desc': '感到危险或害怕'},
    {'id': '悲伤',      'emoji': '\U0001f622', 'color': '#3498db', 'desc': '因问题影响生活而难过'},
    {'id': '一般',      'emoji': '\U0001f610', 'color': '#95a5a6', 'desc': '没有特别强烈的情绪'},
    {'id': '满意',      'emoji': '\U0001f60a', 'color': '#27ae60', 'desc': '问题已解决或基本满意'},
]

CATEGORIES = [
    '社区管理', '违建安全', '噪音扰民', '小区门禁',
    '停车管理', '物业维修', '垃圾环境', '其他'
]

EMOTION_MAP = {e['id']: e for e in EMOTIONS}


# ── 页面路由 ──────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('crowdmap.html',
                           emotions=EMOTIONS,
                           categories=CATEGORIES)


# ── API ────────────────────────────────────────────────────
@app.route('/api/complaints', methods=['GET'])
def get_complaints():
    conn = get_db()
    rows = conn.execute(
        'SELECT * FROM complaints ORDER BY created_at DESC'
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/api/complaints', methods=['POST'])
def add_complaint():
    data = request.get_json()
    if not data:
        return jsonify({'error': '请求数据为空'}), 400

    lng = data.get('lng')
    lat = data.get('lat')
    emotion = data.get('emotion')

    if not all([lng, lat, emotion]):
        return jsonify({'error': '缺少必填字段: 经纬度、情绪'}), 400
    if emotion not in EMOTION_MAP:
        return jsonify({'error': f'不支持的情绪类型: {emotion}'}), 400

    conn = get_db()
    conn.execute(
        'INSERT INTO complaints (lng, lat, emotion, category, notes) VALUES (?, ?, ?, ?, ?)',
        (lng, lat, emotion, data.get('category', ''), data.get('notes', ''))
    )
    conn.commit()
    cid = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
    conn.close()
    return jsonify({'id': cid, 'message': '标注成功！'}), 201


@app.route('/api/delete/<int:cid>', methods=['DELETE'])
def delete_complaint(cid):
    conn = get_db()
    conn.execute('DELETE FROM complaints WHERE id=?', (cid,))
    conn.commit()
    conn.close()
    return jsonify({'message': '已删除'}), 200


@app.route('/api/stats')
def get_stats():
    conn = get_db()
    total = conn.execute('SELECT COUNT(*) FROM complaints').fetchone()[0]
    emotion_stats = conn.execute(
        'SELECT emotion, COUNT(*) as count FROM complaints GROUP BY emotion ORDER BY count DESC'
    ).fetchall()
    category_stats = conn.execute(
        'SELECT category, COUNT(*) as count FROM complaints GROUP BY category ORDER BY count DESC'
    ).fetchall()
    conn.close()
    return jsonify({
        'total': total,
        'emotions': [{'emotion': r['emotion'], 'count': r['count']} for r in emotion_stats],
        'categories': [{'category': r['category'], 'count': r['count']} for r in category_stats]
    })


@app.route('/api/export/csv')
def export_csv():
    conn = get_db()
    rows = conn.execute(
        'SELECT * FROM complaints ORDER BY created_at'
    ).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', '经度', '纬度', '情绪', '类别', '备注', '标注时间'])
    for r in rows:
        writer.writerow([
            r['id'], r['lng'], r['lat'], r['emotion'],
            r['category'], r['notes'], r['created_at']
        ])
    output.seek(0)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'投诉标注数据_{timestamp}.csv',
    )


@app.route('/api/clear', methods=['DELETE'])
def clear_all():
    conn = get_db()
    conn.execute('DELETE FROM complaints')
    conn.commit()
    conn.close()
    return jsonify({'message': '已清空所有数据'}), 200


if __name__ == '__main__':
    import sys
    production = '--prod' in sys.argv
    if production:
        print('[OK] 生产模式请使用: gunicorn -w 4 -b 0.0.0.0:5000 crowdmap_app:app')
    else:
        port = int(os.environ.get('PORT', 5000))
        print(f'[OK] 启动投诉标注平台 (开发模式)')
        print(f'     浏览器打开: http://127.0.0.1:{port}')
        app.run(debug=True, host='0.0.0.0', port=port)
