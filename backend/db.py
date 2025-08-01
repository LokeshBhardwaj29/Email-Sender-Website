import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',         # or your DB host
        user='root',
        password='mainsjee008@',
        database='email'
    )
