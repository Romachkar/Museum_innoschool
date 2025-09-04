from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
import os
import logging
from werkzeug.utils import secure_filename
import sqlite3
from math import ceil

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.secret_key = 'your_secret_key'  # Для использования сессий

# Настройка логирования
logging.basicConfig(level=logging.INFO)

buttons = [
    {'name': 'Выпускники', 'url': 'alumni'},
    {'name': 'История', 'url': 'history'},
    {'name': 'Галерея', 'url': 'gallery'},
    {'name': 'Достижения', 'url': 'achievements'}
]

# Пароль для входа в админ-панель
ADMIN_PASSWORD = "10142009"

# Создание базы данных и таблиц для достижений, выпускников, галереи и истории
def init_db():
    with sqlite3.connect('museum.db') as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                photo TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alumni (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                photo TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS gallery (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                photo TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                photo TEXT,
                video TEXT,
                year TEXT
            )
        ''')
        conn.commit()

init_db()

def dict_factory(cursor, row):
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

@app.route('/')
def index():
    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM achievements ORDER BY id DESC LIMIT 3')
        achievements_data = cursor.fetchall()
        cursor.execute('SELECT * FROM gallery ORDER BY id DESC LIMIT 6')
        gallery_data = cursor.fetchall()
    return render_template('index.html', buttons=buttons, achievements_data=achievements_data, gallery=gallery_data, dark_mode=session.get('dark_mode', False))

@app.route('/alumni', methods=['GET', 'POST'])
def alumni():
    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM alumni')
        alumni_data = cursor.fetchall()
    search_query = request.args.get('search', '')
    filtered_alumni = [alumnus for alumnus in alumni_data if search_query.lower() in alumnus['name'].lower() or search_query.lower() in alumnus['description'].lower()]
    return render_template('alumni.html', alumni=filtered_alumni, search_query=search_query, dark_mode=session.get('dark_mode', False))

@app.route('/history')
def history():
    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM history ORDER BY id DESC')
        history_data = cursor.fetchall()
    return render_template('history.html', history=history_data, dark_mode=session.get('dark_mode', False))

@app.route('/facts', methods=['GET', 'POST'])
def facts():
    if request.method == 'POST':
        file = request.files['file']
        if file:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            flash('Файл успешно загружен', 'success')
            return redirect(url_for('facts'))
        else:
            flash('Ошибка загрузки файла', 'danger')
    return render_template('facts.html', dark_mode=session.get('dark_mode', False))

@app.route('/gallery')
def gallery():
    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM gallery')
        gallery_data = cursor.fetchall()
    page = request.args.get('page', 1, type=int)
    per_page = 6
    offset = (page - 1) * per_page
    paginated_gallery = gallery_data[offset:offset + per_page]
    total_pages = ceil(len(gallery_data) / per_page)
    return render_template('gallery.html', gallery=paginated_gallery, page=page, total_pages=total_pages, dark_mode=session.get('dark_mode', False))

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        name = request.form['name']
        message = request.form['message']
        if name and message:
            # Здесь можно добавить логику для сохранения данных обратной связи
            flash('Сообщение успешно отправлено', 'success')
            return redirect(url_for('feedback'))
        else:
            flash('Пожалуйста, заполните все поля', 'danger')
    return render_template('feedback.html', dark_mode=session.get('dark_mode', False))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        password = request.form['password']
        if password == ADMIN_PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Неверный пароль', 'danger')
    return render_template('admin_login.html', dark_mode=session.get('dark_mode', False))

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('admin'))
    admin_links = [
        {'name': 'Управление достижениями', 'url': 'admin_achievements'},
        {'name': 'Управление галереей', 'url': 'admin_gallery'},
        {'name': 'Управление выпускниками', 'url': 'admin_alumni'},
        {'name': 'Управление историей', 'url': 'admin_history'}  # Новая ссылка
    ]
    return render_template('admin_dashboard.html', admin_links=admin_links, dark_mode=session.get('dark_mode', False))

@app.route('/admin/achievements', methods=['GET', 'POST'])
def admin_achievements():
    if not session.get('logged_in'):
        return redirect(url_for('admin'))
    if request.method == 'POST':
        new_text = request.form['new_text']
        photo = request.files['photo']
        if new_text and photo:
            try:
                filename = secure_filename(photo.filename)
                photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                with sqlite3.connect('museum.db') as conn:
                    cursor = conn.cursor()
                    cursor.execute('INSERT INTO achievements (text, photo) VALUES (?, ?)', (new_text, filename))
                    conn.commit()
                flash('Достижение успешно добавлено', 'success')
                return redirect(url_for('admin_achievements'))
            except Exception as e:
                logging.error(f"Ошибка при загрузке фото: {e}")
                flash('Ошибка при загрузке фото', 'danger')
        else:
            flash('Пожалуйста, заполните все поля', 'danger')
    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM achievements ORDER BY id DESC')
        achievements_data = cursor.fetchall()
    return render_template('admin_achievements.html', achievements=achievements_data, dark_mode=session.get('dark_mode', False))

@app.route('/admin/achievements/delete/<int:id>', methods=['POST'])
def delete_achievement(id):
    if not session.get('logged_in'):
        return redirect(url_for('admin'))
    with sqlite3.connect('museum.db') as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT photo FROM achievements WHERE id = ?', (id,))
        photo_to_delete = cursor.fetchone()
        if photo_to_delete:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], photo_to_delete[0]))
        cursor.execute('DELETE FROM achievements WHERE id = ?', (id,))
        conn.commit()
    flash('Достижение успешно удалено', 'success')
    return redirect(url_for('admin_achievements'))

@app.route('/admin/gallery', methods=['GET', 'POST'])
def admin_gallery():
    # Проверка авторизации
    if not session.get('logged_in'):
        return redirect(url_for('admin'))

    # Обработка POST-запроса (добавление фото)
    if request.method == 'POST':
        if 'photo' not in request.files:
            flash('Файл не выбран', 'danger')
            return redirect(url_for('admin_gallery'))

        photo = request.files['photo']
        if photo.filename == '':
            flash('Файл не выбран', 'danger')
            return redirect(url_for('admin_gallery'))

        if photo:
            filename = secure_filename(photo.filename)
            try:
                # Сохраняем файл на сервер
                photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

                # Добавляем запись в базу данных
                with sqlite3.connect('museum.db') as conn:
                    cursor = conn.cursor()
                    cursor.execute('INSERT INTO gallery (photo) VALUES (?)', (filename,))
                    conn.commit()

                flash('Фото успешно добавлено', 'success')
            except Exception as e:
                logging.error(f"Ошибка при загрузке файла: {e}")
                flash('Ошибка при загрузке файла', 'danger')

            return redirect(url_for('admin_gallery'))

    # Обработка GET-запроса (отображение галереи)
    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM gallery ORDER BY id DESC')
        gallery_data = cursor.fetchall()

    return render_template('admin_gallery.html', gallery=gallery_data, dark_mode=session.get('dark_mode', False))

@app.route('/admin/gallery/delete/<int:id>', methods=['POST'])
def delete_photo(id):  # ← Должно совпадать с именем в url_for
    if not session.get('logged_in'):
        return redirect(url_for('admin'))

    try:
        with sqlite3.connect('museum.db') as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT photo FROM gallery WHERE id = ?', (id,))
            photo_to_delete = cursor.fetchone()

            if photo_to_delete and photo_to_delete[0]:
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], photo_to_delete[0])
                if os.path.exists(file_path):
                    os.remove(file_path)

            cursor.execute('DELETE FROM gallery WHERE id = ?', (id,))
            conn.commit()

        flash('Фото успешно удалено', 'success')
    except Exception as e:
        logging.error(f"Ошибка удаления: {str(e)}")
        flash('Ошибка при удалении фото', 'danger')

    return redirect(url_for('admin_gallery'))

@app.route('/admin/alumni', methods=['GET', 'POST'])
def admin_alumni():
    if not session.get('logged_in'):
        return redirect(url_for('admin'))
    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        photo = request.files['photo']
        if name and description and photo:
            filename = secure_filename(photo.filename)
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            with sqlite3.connect('museum.db') as conn:
                cursor = conn.cursor()
                cursor.execute('INSERT INTO alumni (name, description, photo) VALUES (?, ?, ?)', (name, description, filename))
                conn.commit()
            flash('Выпускник успешно добавлен', 'success')
            return redirect(url_for('admin_alumni'))
        else:
            flash('Пожалуйста, заполните все поля', 'danger')
    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM alumni ORDER BY id DESC')
        alumni_data = cursor.fetchall()
    return render_template('admin_alumni.html', alumni=alumni_data, dark_mode=session.get('dark_mode', False))

@app.route('/admin/alumni/delete/<int:id>', methods=['POST'])
def delete_alumni(id):
    if not session.get('logged_in'):
        return redirect(url_for('admin'))
    with sqlite3.connect('museum.db') as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT photo FROM alumni WHERE id = ?', (id,))
        photo_to_delete = cursor.fetchone()
        if photo_to_delete:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], photo_to_delete[0]))
        cursor.execute('DELETE FROM alumni WHERE id = ?', (id,))
        conn.commit()
    flash('Выпускник успешно удален', 'success')
    return redirect(url_for('admin_alumni'))

@app.route('/admin/history', methods=['GET', 'POST'])
def admin_history():
    if not session.get('logged_in'):
        return redirect(url_for('admin'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        year = request.form.get('year', '')
        photo = request.files.get('photo')
        video = request.files.get('video')

        if title and description:
            photo_filename = None
            video_filename = None

            if photo:
                photo_filename = secure_filename(photo.filename)
                photo.save(os.path.join(app.config['UPLOAD_FOLDER'], photo_filename))

            if video:
                video_filename = secure_filename(video.filename)
                video.save(os.path.join(app.config['UPLOAD_FOLDER'], video_filename))

            with sqlite3.connect('museum.db') as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO history (title, description, photo, video, year)
                    VALUES (?, ?, ?, ?, ?)
                ''', (title, description, photo_filename, video_filename, year))
                conn.commit()

            flash('Событие успешно добавлено', 'success')
            return redirect(url_for('admin_history'))
        else:
            flash('Пожалуйста, заполните все обязательные поля', 'danger')

    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM history ORDER BY id DESC')
        history_data = cursor.fetchall()

    return render_template('admin_history.html', history=history_data, dark_mode=session.get('dark_mode', False))


@app.route('/admin/history/delete/<int:id>', methods=['POST'])
def delete_history(id):
    if not session.get('logged_in'):
        return redirect(url_for('admin'))

    try:
        with sqlite3.connect('museum.db') as conn:
            conn.row_factory = sqlite3.Row  # Используем row factory для доступа по имени
            cursor = conn.cursor()

            # Получаем данные о файлах
            cursor.execute('SELECT photo, video FROM history WHERE id = ?', (id,))
            files_to_delete = cursor.fetchone()

            # Удаляем файлы
            if files_to_delete:
                if files_to_delete['photo']:  # Теперь доступ по имени работает
                    os.remove(os.path.join(app.config['UPLOAD_FOLDER'], files_to_delete['photo']))
                if files_to_delete['video']:
                    os.remove(os.path.join(app.config['UPLOAD_FOLDER'], files_to_delete['video']))

            # Удаляем запись из БД
            cursor.execute('DELETE FROM history WHERE id = ?', (id,))
            conn.commit()

        flash('Событие успешно удалено', 'success')
    except Exception as e:
        logging.error(f"Ошибка удаления: {str(e)}")
        flash('Ошибка при удалении события', 'danger')

    return redirect(url_for('admin_history'))
@app.route('/admin/logout')
def admin_logout():
    session.pop('logged_in', None)
    flash('Вы успешно вышли из системы', 'success')
    return redirect(url_for('index'))

@app.route('/toggle-dark-mode', methods=['POST'])
def toggle_dark_mode():
    session['dark_mode'] = not session.get('dark_mode', False)
    return redirect(request.referrer)

@app.route('/achievements', methods=['GET'])
def achievements():
    search_query = request.args.get('search', '')
    with sqlite3.connect('museum.db') as conn:
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        if search_query:
            cursor.execute("SELECT * FROM achievements WHERE text LIKE ? ORDER BY id DESC", ('%' + search_query + '%',))
        else:
            cursor.execute('SELECT * FROM achievements ORDER BY id DESC')
        achievements_data = cursor.fetchall()
    return render_template('achievements.html', achievements=achievements_data, search_query=search_query, dark_mode=session.get('dark_mode', False))

if __name__ == '__main__':
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)
