import os
import threading
from flask import Flask, jsonify, Response
from models import db, Notification, init_db
from consumer import start_consumer

app = Flask(__name__)
init_db(app)

@app.route('/notifications', methods=['GET'])
def get_notifications():
    try:
        notifications = Notification.query.all()
        return jsonify([n.to_dict() for n in notifications]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/notifications/<notification_id>', methods=['GET'])
def get_notification(notification_id):
    try:
        notification = Notification.query.get(notification_id)
        if not notification:
            return jsonify({"error": "Notification record not found"}), 404
        return jsonify(notification.to_dict()), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/notifications/<notification_id>/xml', methods=['GET'])
def get_notification_xml(notification_id):
    try:
        notification = Notification.query.get(notification_id)
        if not notification:
            return Response("<error>Notification record not found</error>", status=404, mimetype='application/xml')
        
        # Return XML content with correct Content-Type header
        return Response(notification.message_xml, mimetype='application/xml')
    except Exception as e:
        return Response(f"<error>{str(e)}</error>", status=500, mimetype='application/xml')

if __name__ == '__main__':
    # Start consumer daemon
    print("[*] Starting Notification Service Consumer Thread...")
    threading.Thread(target=start_consumer, args=(app,), daemon=True).start()

    port = int(os.getenv("NOTIFICATION_PORT", 8005))
    app.run(host='0.0.0.0', port=port, debug=True, use_reloader=False)
