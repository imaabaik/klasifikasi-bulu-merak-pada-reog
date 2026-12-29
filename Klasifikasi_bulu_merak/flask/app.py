import base64, io, json
import numpy as np
import tensorflow as tf
import mysql.connector
from flask import Flask, render_template, request
from PIL import Image, ImageOps

app = Flask(__name__)
BATAS = 0.90
model = tf.keras.models.load_model('model_bulu.h5')
classes = json.load(open('classes.json'))


def query(sql, data=(), ambil=False):
    db = mysql.connector.connect(host='127.0.0.1', user='reog', password='reog123', database='reog_db')
    cur = db.cursor(dictionary=True)
    cur.execute(sql, data)
    baris = cur.fetchall() if ambil else None
    db.commit()
    db.close()
    return baris


@app.route('/', methods=['GET', 'POST'])
def index():
    hasil = foto = None
    if request.method == 'POST':
        file = request.files.get('gambar')
        try:
            img = ImageOps.exif_transpose(Image.open(file.stream)).convert('RGB')
        except Exception:
            return render_template('index.html', hasil='Gagal membaca gambar')
        buf = io.BytesIO()
        img.save(buf, 'JPEG')
        foto = base64.b64encode(buf.getvalue()).decode()
        x = tf.image.resize(np.array(img), (224, 224))
        prob = model.predict(x[None])[0]
        i = int(prob.argmax())
        label = classes[i].replace('_', ' ') if prob[i] >= BATAS else 'tidak dikenali'
        skor = round(float(prob[i]) * 100, 2)
        query('INSERT INTO riwayat (nama_file, hasil, skor) VALUES (%s, %s, %s)',
              (file.filename[:255], label, skor))
        hasil = f'{label} ({skor}%)'
    return render_template('index.html', hasil=hasil, foto=foto)


@app.route('/history')
def history():
    data = query('SELECT * FROM riwayat ORDER BY id DESC', ambil=True)
    return render_template('history.html', data=data)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
