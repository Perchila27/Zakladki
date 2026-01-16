import sqlite3

DATABASE = 'bookmarks.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Позволяет обращаться к столбцам по именам
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            title TEXT,
            description TEXT,
            category_id INTEGER,
            added_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (category_id) REFERENCES categories (id)
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS link_tags (
            link_id INTEGER,
            tag_id INTEGER,
            PRIMARY KEY (link_id, tag_id),
            FOREIGN KEY (link_id) REFERENCES links (id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags (id) ON DELETE CASCADE
        )
    ''')
    conn.commit()
    conn.close()

# === Категории ===
def get_categories():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM categories ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [{'id': r['id'], 'name': r['name']} for r in rows]

def add_category(name):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # Категория уже существует
    conn.close()

def update_category(category_id, name):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE categories SET name = ? WHERE id = ?", (name, category_id))
    conn.commit()
    conn.close()

def delete_category(category_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
    conn.close()

# === Теги ===
def get_tags():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM tags ORDER BY name")
    rows = cur.fetchall()
    conn.close()
    return [{'id': r['id'], 'name': r['name']} for r in rows]

def add_tag(name):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO tags (name) VALUES (?)", (name,))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    conn.close()

def delete_tag(tag_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
    conn.commit()
    conn.close()

def merge_tags(from_tag_name, to_tag_name):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM tags WHERE name = ?", (from_tag_name,))
    from_row = cur.fetchone()
    cur.execute("SELECT id FROM tags WHERE name = ?", (to_tag_name,))
    to_row = cur.fetchone()
    if from_row and to_row:
        from_id = from_row[0]
        to_id = to_row[0]
        cur.execute("UPDATE link_tags SET tag_id = ? WHERE tag_id = ?", (to_id, from_id))
        cur.execute("DELETE FROM tags WHERE id = ?", (from_id,))
        conn.commit()
    conn.close()

# === Ссылки ===
def add_link(url, title, description, category_id, tags):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT INTO links (url, title, description, category_id) VALUES (?, ?, ?, ?)",
                (url, title, description, category_id))
    link_id = cur.lastrowid

    for tag_name in tags:
        cur.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag_name,))
        cur.execute("SELECT id FROM tags WHERE name = ?", (tag_name,))
        tag_id = cur.fetchone()[0]
        cur.execute("INSERT INTO link_tags (link_id, tag_id) VALUES (?, ?)", (link_id, tag_id))

    conn.commit()
    conn.close()

def get_links(link_id=None):
    conn = get_db()
    cur = conn.cursor()
    if link_id:
        cur.execute('''
            SELECT l.*, c.name as category_name
            FROM links l
            LEFT JOIN categories c ON l.category_id = c.id
            WHERE l.id = ?
        ''', (link_id,))
    else:
        cur.execute('''
            SELECT l.*, c.name as category_name
            FROM links l
            LEFT JOIN categories c ON l.category_id = c.id
            ORDER BY l.added_at DESC
        ''')

    links = []
    rows = cur.fetchall()
    for row in rows:
        cur.execute('''
            SELECT t.name FROM tags t
            JOIN link_tags lt ON t.id = lt.tag_id
            WHERE lt.link_id = ?
        ''', (row['id'],))
        tag_names = [r[0] for r in cur.fetchall()]
        links.append({
            'id': row['id'],
            'url': row['url'],
            'title': row['title'],
            'description': row['description'],
            'category_id': row['category_id'],
            'category_name': row['category_name'] or 'Без категории',
            'tags': tag_names,
            'added_at': row['added_at']
        })
    conn.close()
    return links

def update_link(link_id, url, title, description, category_id, tags):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        UPDATE links SET url = ?, title = ?, description = ?, category_id = ?
        WHERE id = ?
    ''', (url, title, description, category_id, link_id))

    # Удаляем старые теги
    cur.execute("DELETE FROM link_tags WHERE link_id = ?", (link_id,))

    # Добавляем новые
    for tag_name in tags:
        cur.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag_name,))
        cur.execute("SELECT id FROM tags WHERE name = ?", (tag_name,))
        tag_id = cur.fetchone()[0]
        cur.execute("INSERT INTO link_tags (link_id, tag_id) VALUES (?, ?)", (link_id, tag_id))

    conn.commit()
    conn.close()

def delete_link(link_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM links WHERE id = ?", (link_id,))
    conn.commit()
    conn.close()

# === Фильтрация и поиск ===
def get_links_by_category(category_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        SELECT l.*, c.name as category_name
        FROM links l
        LEFT JOIN categories c ON l.category_id = c.id
        WHERE l.category_id = ?
        ORDER BY l.added_at DESC
    ''', (category_id,))
    links = []
    rows = cur.fetchall()
    for row in rows:
        cur.execute('''
            SELECT t.name FROM tags t
            JOIN link_tags lt ON t.id = lt.tag_id
            WHERE lt.link_id = ?
        ''', (row['id'],))
        tag_names = [r[0] for r in cur.fetchall()]
        links.append({
            'id': row['id'],
            'url': row['url'],
            'title': row['title'],
            'description': row['description'],
            'category_id': row['category_id'],
            'category_name': row['category_name'] or 'Без категории',
            'tags': tag_names,
            'added_at': row['added_at']
        })
    conn.close()
    return links

def get_links_by_tags(tag_ids):
    if not tag_ids:
        return []
    placeholders = ','.join('?' * len(tag_ids))
    conn = get_db()
    cur = conn.cursor()
    cur.execute(f'''
        SELECT DISTINCT l.*, c.name as category_name
        FROM links l
        JOIN link_tags lt ON l.id = lt.link_id
        JOIN categories c ON l.category_id = c.id
        WHERE lt.tag_id IN ({placeholders})
        ORDER BY l.added_at DESC
    ''', tag_ids)
    links = []
    rows = cur.fetchall()
    for row in rows:
        cur.execute('''
            SELECT t.name FROM tags t
            JOIN link_tags lt ON t.id = lt.tag_id
            WHERE lt.link_id = ?
        ''', (row['id'],))
        tag_names = [r[0] for r in cur.fetchall()]
        links.append({
            'id': row['id'],
            'url': row['url'],
            'title': row['title'],
            'description': row['description'],
            'category_id': row['category_id'],
            'category_name': row['category_name'] or 'Без категории',
            'tags': tag_names,
            'added_at': row['added_at']
        })
    conn.close()
    return links

def search_links(query):
    conn = get_db()
    cur = conn.cursor()
    search_term = f'%{query}%'
    cur.execute('''
        SELECT DISTINCT l.*, c.name as category_name
        FROM links l
        LEFT JOIN categories c ON l.category_id = c.id
        LEFT JOIN link_tags lt ON l.id = lt.link_id
        LEFT JOIN tags t ON lt.tag_id = t.id
        WHERE l.url LIKE ? OR l.title LIKE ? OR l.description LIKE ? OR t.name LIKE ?
        ORDER BY l.added_at DESC
    ''', (search_term, search_term, search_term, search_term))
    links = []
    rows = cur.fetchall()
    for row in rows:
        cur.execute('''
            SELECT t.name FROM tags t
            JOIN link_tags lt ON t.id = lt.tag_id
            WHERE lt.link_id = ?
        ''', (row['id'],))
        tag_names = [r[0] for r in cur.fetchall()]
        links.append({
            'id': row['id'],
            'url': row['url'],
            'title': row['title'],
            'description': row['description'],
            'category_id': row['category_id'],
            'category_name': row['category_name'] or 'Без категории',
            'tags': tag_names,
            'added_at': row['added_at']
        })
    conn.close()
    return links
