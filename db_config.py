import mysql.connector


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root",
        database="retailvision_db"
    )


def get_user(username, password):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM users WHERE username=%s AND password=%s",
        (username, password)
    )

    user = cursor.fetchone()

    cursor.close()
    conn.close()

    return user


def save_upload_history(username, file_name, dataset_type):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO upload_history (username, file_name, dataset_type)
        VALUES (%s, %s, %s)
        """,
        (username, file_name, dataset_type)
    )

    conn.commit()
    cursor.close()
    conn.close()


def save_analytics_log(username, action_name):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO analytics_logs (username, action_name)
        VALUES (%s, %s)
        """,
        (username, action_name)
    )

    conn.commit()
    cursor.close()
    conn.close()


def get_upload_history():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT username, file_name, dataset_type, uploaded_at
        FROM upload_history
        ORDER BY uploaded_at DESC
        LIMIT 20
        """
    )

    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    return rows