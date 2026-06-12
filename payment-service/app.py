import os
import threading
from flask import Flask, jsonify
from models import db, Payment, init_db
from consumer import start_consumer

app = Flask(__name__)
init_db(app)

@app.route('/payments', methods=['GET'])
def get_payments():
    try:
        payments = Payment.query.all()
        return jsonify([p.to_dict() for p in payments]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/payments/<payment_id>', methods=['GET'])
def get_payment(payment_id):
    try:
        payment = Payment.query.get(payment_id)
        if not payment:
            return jsonify({"error": "Payment record not found"}), 404
        return jsonify(payment.to_dict()), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Start RabbitMQ consumer as a background thread
    print("[*] Starting Payment Service Consumer Thread...")
    threading.Thread(target=start_consumer, args=(app,), daemon=True).start()
    
    port = int(os.getenv("PAYMENT_PORT", 8003))
    app.run(host='0.0.0.0', port=port, debug=True, use_reloader=False) # use_reloader=False prevents launching the consumer thread twice in Flask debug mode!
