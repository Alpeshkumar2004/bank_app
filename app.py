from flask import Flask, request, jsonify
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='your_password',
        database='banking_system'
    )

@app.route('/')
def index():
    return "Bank system backend running."  # minimal root response

@app.route('/create_account', methods=['POST'])
def create_account():
    name = request.form.get('name')
    initial_deposit = request.form.get('initial-deposit', type=float, default=0.0)
    password = request.form.get('password')

    if not name or password is None:
        return jsonify({'status': 'error', 'message': 'Name and password are required.'}), 400

    password_hash = generate_password_hash(password)

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO accounts (name, balance, password_hash) VALUES (%s, %s, %s)',
        (name, initial_deposit, password_hash)
    )
    conn.commit()
    new_id = cursor.lastrowid
    cursor.close()
    conn.close()

    return str(new_id)

@app.route('/deposit', methods=['POST'])
def deposit():
    account_id = request.form.get('deposit-id')
    amount = request.form.get('deposit-amount', type=float, default=0.0)
    submitted_password = request.form.get('deposit-password')

    if not account_id or submitted_password is None:
        return jsonify({'status': 'error', 'message': 'Account ID and password required.'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT password_hash FROM accounts WHERE id = %s',
        (account_id,)
    )
    row = cursor.fetchone()
    if not row or not check_password_hash(row[0], submitted_password):
        cursor.close()
        conn.close()
        return jsonify({'status': 'error', 'message': 'Wrong account password.'}), 403

    cursor.execute(
        'UPDATE accounts SET balance = balance + %s WHERE id = %s',
        (amount, account_id)
    )
    cursor.execute(
        'INSERT INTO transactions (account_id, type, amount) VALUES (%s, %s, %s)',
        (account_id, 'Deposit', amount)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'status': 'success', 'message': f'Deposited {amount} to Account ID: {account_id}.'})

@app.route('/withdraw', methods=['POST'])
def withdraw():
    account_id = request.form.get('withdraw-id')
    amount = request.form.get('withdraw-amount', type=float, default=0.0)
    submitted_password = request.form.get('withdraw-password')

    if not account_id or submitted_password is None:
        return jsonify({'status': 'error', 'message': 'Account ID and password required.'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT balance, password_hash FROM accounts WHERE id = %s',
        (account_id,)
    )
    row = cursor.fetchone()
    if not row or not check_password_hash(row[1], submitted_password):
        cursor.close()
        conn.close()
        return jsonify({'status': 'error', 'message': 'Wrong account password.'}), 403

    balance = row[0]
    if balance < amount:
        cursor.close()
        conn.close()
        return jsonify({'status': 'error', 'message': 'Insufficient funds.'}), 400

    cursor.execute(
        'UPDATE accounts SET balance = balance - %s WHERE id = %s',
        (amount, account_id)
    )
    cursor.execute(
        'INSERT INTO transactions (account_id, type, amount) VALUES (%s, %s, %s)',
        (account_id, 'Withdraw', amount)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'status': 'success', 'message': f'Withdrew {amount} from Account ID: {account_id}.'})

@app.route('/check_balance', methods=['POST'])
def check_balance():
    account_id = request.form.get('balance-id')
    submitted_password = request.form.get('balance-password')

    if not account_id or submitted_password is None:
        return jsonify({'status': 'error', 'message': 'Account ID and password required.'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT balance, password_hash FROM accounts WHERE id = %s',
        (account_id,)
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row or not check_password_hash(row[1], submitted_password):
        return jsonify({'status': 'error', 'message': 'Wrong account password.'}), 403

    return jsonify({'status': 'success', 'account_id': account_id, 'balance': row[0]})

@app.route('/transaction_history', methods=['POST'])
def transaction_history():
    account_id = request.form.get('history-id')
    submitted_password = request.form.get('history-password')

    if not account_id or submitted_password is None:
        return jsonify({'status': 'error', 'message': 'Account ID and password required.'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT password_hash FROM accounts WHERE id = %s',
        (account_id,)
    )
    row = cursor.fetchone()
    if not row or not check_password_hash(row[0], submitted_password):
        cursor.close()
        conn.close()
        return jsonify({'status': 'error', 'message': 'Wrong account password.'}), 403

    cursor.execute(
        'SELECT type, amount, date FROM transactions WHERE account_id = %s ORDER BY date DESC',
        (account_id,)
    )
    transactions_data = cursor.fetchall()
    cursor.close()
    conn.close()

    return jsonify({'status': 'success', 'transactions': transactions_data})

if __name__ == '__main__':
    app.run(debug=True)