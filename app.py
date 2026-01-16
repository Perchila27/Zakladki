from flask import Flask, render_template, request, redirect, url_for, jsonify, send_file
import sqlite3
import csv
import json
import os
from datetime import datetime

from database import init_db, get_db, get_categories, get_tags, add_link, get_links, update_link, delete_link, \
    add_category, update_category, delete_category, add_tag, delete_tag, merge_tags, get_links_by_category, \
    get_links_by_tags, search_links

app = Flask(__name__)
app.config['DATABASE'] = 'bookmarks.db'

@app.route('/')
def index():
    categories = get_categories()
    tags = get_tags()
    links = get_links()
    return render_template('index.html', categories=categories, tags=tags, links=links)

@app.route('/add', methods=['GET', 'POST'])
def add_link_route():
    if request.method == 'POST':
        url = request.form['url'].strip()
        title = request.form['title'].strip()
        description = request.form['description'].strip()
        category_id = request.form['category_id']
        tag_input = request.form['tags'].strip()

        if not url:
            return "URL обязателен!", 400

        # Создаём теги из строки (разделяем по запятым/пробелам)
        tags = [tag.strip().lstrip('#') for tag in tag_input.split(',') if tag.strip()]
        tags = [tag for tag in tags if tag]  # Убираем пустые

        add_link(url, title, description, category_id, tags)
        return redirect(url_for('index'))

    categories = get_categories()
    tags = get_tags()
    return render_template('add_link.html', categories=categories, tags=tags)

@app.route('/edit/<int:link_id>', methods=['GET', 'POST'])
def edit_link(link_id):
    if request.method == 'POST':
        url = request.form['url'].strip()
        title = request.form['title'].strip()
        description = request.form['description'].strip()
        category_id = request.form['category_id']
        tag_input = request.form['tags'].strip()

        if not url:
            return "URL обязателен!", 400

        tags = [tag.strip().lstrip('#') for tag in tag_input.split(',') if tag.strip()]
        tags = [tag for tag in tags if tag]

        update_link(link_id, url, title, description, category_id, tags)
        return redirect(url_for('index'))

    link = get_links(link_id)[0] if get_links(link_id) else None
    categories = get_categories()
    tags = get_tags()
    if link:
        # Получаем текущие теги для этой ссылки
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT tag_name FROM link_tags lt JOIN tags t ON lt.tag_id = t.id WHERE lt.link_id = ?", (link_id,))
        current_tags = [row[0] for row in cur.fetchall()]
        link['current_tags'] = ', '.join(current_tags)
    return render_template('add_link.html', link=link, categories=categories, tags=tags, edit_mode=True)

@app.route('/delete/<int:link_id>')
def delete_link_route(link_id):
    delete_link(link_id)
    return redirect(url_for('index'))

@app.route('/category/add', methods=['POST'])
def add_category_route():
    name = request.form['name'].strip()
    if name:
        add_category(name)
    return redirect(url_for('index'))

@app.route('/category/update/<int:category_id>', methods=['POST'])
def update_category_route(category_id):
    name = request.form['name'].strip()
    if name:
        update_category(category_id, name)
    return redirect(url_for('index'))

@app.route('/category/delete/<int:category_id>')
def delete_category_route(category_id):
    delete_category(category_id)
    return redirect(url_for('index'))

@app.route('/tag/add', methods=['POST'])
def add_tag_route():
    name = request.form['name'].strip().lstrip('#')
    if name:
        add_tag(name)
    return redirect(url_for('index'))

@app.route('/tag/delete/<int:tag_id>')
def delete_tag_route(tag_id):
    delete_tag(tag_id)
    return redirect(url_for('index'))

@app.route('/tag/merge', methods=['POST'])
def merge_tags_route():
    from_tag = request.form['from_tag'].strip().lstrip('#')
    to_tag = request.form['to_tag'].strip().lstrip('#')
    if from_tag and to_tag:
        merge_tags(from_tag, to_tag)
    return redirect(url_for('index'))

@app.route('/filter')
def filter_links():
    category_id = request.args.get('category_id', type=int)
    tag_ids = request.args.getlist('tag_id', type=int)
    search_query = request.args.get('search', '').strip()

    links = search_links(search_query, category_id, tag_ids)
    categories = get_categories()
    tags = get_tags()
    return render_template('index.html', categories=categories, tags=tags, links=links)

@app.route('/export/json')
def export_json():
    links = get_links()
    data = []
    for link in links:
        data.append({
            "url": link['url'],
            "title": link['title'],
            "description": link['description'],
            "category": link['category_name'],
            "tags": link['tags'],
            "added_at": link['added_at']
        })
    return jsonify(data)

@app.route('/export/csv')
def export_csv():
    links = get_links()
    output = []
    output.append(['URL', 'Title', 'Description', 'Category', 'Tags', 'Added At'])
    for link in links:
        output.append([
            link['url'],
            link['title'],
            link['description'],
            link['category_name'],
            ', '.join(link['tags']),
            link['added_at']
        ])

    import io
    from flask import Response
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerows(output)
    output = si.getvalue().encode('utf-8-sig')  # BOM для Excel
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=bookmarks.csv"}
    )

@app.route('/open/<int:link_id>')
def open_link(link_id):
    link = get_links(link_id)[0] if get_links(link_id) else None
    if link:
        return redirect(link['url'])
    return "Ссылка не найдена", 404

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
