from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import sqlite3
from datetime import datetime, timedelta
import csv
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key'
DB_NAME = 'pantry.db'

# Initialize database
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS pantry_items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        item_name TEXT NOT NULL,
                        quantity INTEGER NOT NULL,
                        unit TEXT,
                        expiry_date TEXT,
                        category TEXT
                    )''')
        conn.commit()

@app.route('/')
def index():
    filter_category = request.args.get('category')
    sort_by = request.args.get('sort_by', 'expiry_date')
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        query = "SELECT * FROM pantry_items"
        params = []
        if filter_category:
            query += " WHERE category = ?"
            params.append(filter_category)
        query += f" ORDER BY {sort_by}"
        c.execute(query, params)
        items = c.fetchall()
    return render_template('index.html', items=items)

@app.route('/add', methods=['POST'])
def add_item():
    item_name = request.form['item_name']
    quantity = request.form['quantity']
    unit = request.form['unit']
    expiry_date = request.form['expiry_date']
    category = request.form['category']

    if not item_name or not quantity:
        flash("Item name and quantity are required.")
        return redirect(url_for('index'))

    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("INSERT INTO pantry_items (item_name, quantity, unit, expiry_date, category) VALUES (?, ?, ?, ?, ?)",
                  (item_name, quantity, unit, expiry_date, category))
        conn.commit()
        flash("Item added successfully.")
    return redirect(url_for('index'))

@app.route('/update/<int:item_id>', methods=['POST'])
def update_item(item_id):
    quantity = request.form['quantity']
    expiry_date = request.form['expiry_date']
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("UPDATE pantry_items SET quantity = ?, expiry_date = ? WHERE id = ?",
                  (quantity, expiry_date, item_id))
        conn.commit()
        flash("Item updated successfully.")
    return redirect(url_for('index'))

@app.route('/delete/<int:item_id>')
def delete_item(item_id):
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM pantry_items WHERE id = ?", (item_id,))
        conn.commit()
        flash("Item deleted successfully.")
    return redirect(url_for('index'))

@app.route('/low_stock')
def low_stock():
    threshold = int(request.args.get('threshold', 5))
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT * FROM pantry_items WHERE quantity <= ?", (threshold,))
        items = c.fetchall()
    return render_template('low_stock.html', items=items, threshold=threshold)

@app.route('/expiring_soon')
def expiring_soon():
    days = int(request.args.get('days', 7))
    today = datetime.today()
    target_date = today + timedelta(days=days)
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT * FROM pantry_items WHERE expiry_date <= ?", (target_date.strftime('%Y-%m-%d'),))
        items = c.fetchall()
    return render_template('expiring_soon.html', items=items, days=days)

@app.route('/export_csv')
def export_csv():
    with sqlite3.connect(DB_NAME) as conn:
        c = conn.cursor()
        c.execute("SELECT * FROM pantry_items")
        items = c.fetchall()

    filename = 'pantry_export.csv'
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ID', 'Item Name', 'Quantity', 'Unit', 'Expiry Date', 'Category'])
        writer.writerows(items)

    return send_file(filename, as_attachment=True)

@app.route('/import_csv', methods=['POST'])
def import_csv():
    file = request.files['file']
    if not file.filename.endswith('.csv'):
        flash("Please upload a valid CSV file.")
        return redirect(url_for('index'))

    os.makedirs('uploads', exist_ok=True)
    filepath = os.path.join('uploads', file.filename)
    file.save(filepath)
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        with sqlite3.connect(DB_NAME) as conn:
            c = conn.cursor()
            for row in reader:
                c.execute("INSERT INTO pantry_items (item_name, quantity, unit, expiry_date, category) VALUES (?, ?, ?, ?, ?)",
                          (row['Item Name'], row['Quantity'], row['Unit'], row['Expiry Date'], row['Category']))
            conn.commit()
    os.remove(filepath)
    flash("CSV imported successfully.")
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
