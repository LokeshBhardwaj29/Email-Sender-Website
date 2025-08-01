from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_mail import Mail, Message
from werkzeug.utils import secure_filename
from db import get_db_connection  # this is your new db.py module
from datetime import datetime

app = Flask(__name__)
CORS(app)  # allow Angular to call this API

# ✅ Configure Email (example: Gmail SMTP)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'lokiwiredsoft2908@gmail.com'  # change to your email
app.config['MAIL_PASSWORD'] = 'ajwu exvd zntc hsct'  # app password

mail = Mail(app)

@app.route('/send-email', methods=['POST'])
def send_email():
    try:
        recipient = request.form.get('to')
        subject = request.form.get('subject')
        message_body = request.form.get('message')

        if not all([recipient, subject, message_body]):
            return jsonify({"error": "Missing email fields"}), 400

        msg = Message(subject, sender=app.config['MAIL_USERNAME'], recipients=[recipient])
        msg.body = message_body

        # Attachments
        files = request.files.getlist('attachments')
        filenames = []
        for file in files:
            if file.filename:
                filename = secure_filename(file.filename)
                filenames.append(filename)
                msg.attach(filename, file.content_type, file.read())

        # Send email
        mail.send(msg)

        # Save to database
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO sent_emails (recipient, subject, message, attachments, created_at) VALUES (%s, %s, %s, %s, %s)",
            (recipient, subject, message_body, ", ".join(filenames), datetime.now())
        )
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"message": "Email sent and logged successfully!"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/email-history', methods=['GET'])
def get_email_history():
    try:
        subject = request.args.get('subject', '')
        recipient = request.args.get('recipient', '')
        from_date = request.args.get('from_date', '')
        to_date = request.args.get('to_date', '')

        query = """
            SELECT id, recipient, subject, message, attachments, created_at
            FROM sent_emails
            WHERE 1 = 1
        """
        params = []

        if subject:
            query += " AND subject LIKE %s"
            params.append(f"%{subject}%")

        if recipient:
            query += " AND recipient LIKE %s"
            params.append(f"%{recipient}%")

        if from_date:
            query += " AND DATE(created_at) >= %s"
            params.append(from_date)

        if to_date:
            query += " AND DATE(created_at) <= %s"
            params.append(to_date)

        query += " ORDER BY created_at DESC"

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params)
        results = cursor.fetchall()
        return jsonify(results), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if cursor: cursor.close()
        if conn: conn.close()
        
from flask import request, jsonify
import os
from werkzeug.utils import secure_filename

UPLOAD_FOLDER = 'uploads'  # Create this folder
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'docx', 'txt'}

@app.route('/drafts/save', methods=['POST'])
def save_draft():
    try:
        # Form fields
        draft_id = request.form.get('id')
        user_id = request.form.get('user_id')
        recipient = request.form.get('recipient', '')
        subject = request.form.get('subject', '')
        body = request.form.get('body', '')

        # File processing
        files = request.files.getlist('attachments')
        saved_files = []

        if not os.path.exists(UPLOAD_FOLDER):
            os.makedirs(UPLOAD_FOLDER)

        for file in files:
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                filepath = os.path.join(UPLOAD_FOLDER, filename)
                file.save(filepath)
                saved_files.append(filename)

        attachments_str = ", ".join(saved_files)

        conn = get_db_connection()
        cursor = conn.cursor()

        if draft_id:
            cursor.execute("""
                UPDATE email_drafts
                SET recipient=%s, subject=%s, body=%s, attachments=%s, updated_at=NOW()
                WHERE id=%s
            """, (recipient, subject, body, attachments_str, draft_id))
        else:
            cursor.execute("""
                INSERT INTO email_drafts (user_id, recipient, subject, body, attachments)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, recipient, subject, body, attachments_str))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({"message": "Draft saved successfully!"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

        
@app.route('/drafts', methods=['GET'])
def get_drafts():
    try:
        user_id = request.args.get('user_id')  # for auth, else remove filter
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = "SELECT * FROM email_drafts WHERE is_deleted = FALSE"
        params = []

        if user_id:
            query += " AND user_id = %s"
            params.append(user_id)

        query += " ORDER BY updated_at DESC"

        cursor.execute(query, params)
        drafts = cursor.fetchall()

        cursor.close()
        conn.close()

        return jsonify(drafts), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@app.route('/drafts/<int:draft_id>', methods=['GET'])
def get_draft_by_id(draft_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM email_drafts WHERE id = %s", (draft_id,))
        draft = cursor.fetchone()
        cursor.close()
        conn.close()

        if draft:
            return jsonify(draft), 200
        else:
            return jsonify({"error": "Draft not found"}), 404

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@app.route('/drafts/delete/<int:draft_id>', methods=['POST'])
def delete_draft(draft_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE email_drafts SET is_deleted = TRUE WHERE id = %s", (draft_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"message": "Draft deleted"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500



if __name__ == "__main__":
    app.run(debug=True)
