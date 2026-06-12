import os
import uuid
import requests
from flask import Flask, jsonify, request
from models import db, Booking, init_db
from publisher import publish_booking_created

app = Flask(__name__)
init_db(app)

SCHEDULE_SERVICE_URL = os.getenv("SCHEDULE_SERVICE_URL", "http://schedule-service:8001")

@app.route('/bookings', methods=['GET'])
def get_bookings():
    try:
        bookings = Booking.query.all()
        return jsonify([b.to_dict() for b in bookings]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/bookings/<booking_id>', methods=['GET'])
def get_booking(booking_id):
    try:
        booking = Booking.query.get(booking_id)
        if not booking:
            return jsonify({"error": "Booking not found"}), 404
        return jsonify(booking.to_dict()), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/bookings', methods=['POST'])
def create_booking():
    data = request.get_json() or {}
    schedule_id = data.get("schedule_id")
    customer_name = data.get("customer_name")
    seat_number = data.get("seat_number") # e.g. "A1,A2"

    if not all([schedule_id, customer_name, seat_number]):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        # Get schedule details from Schedule Service via REST API (No direct DB query!)
        schedule_response = requests.get(f"{SCHEDULE_SERVICE_URL}/schedules/{schedule_id}", timeout=5)
        if schedule_response.status_code != 200:
            return jsonify({"error": "Failed to retrieve schedule details or schedule does not exist"}), 400
        
        schedule_data = schedule_response.json()
        base_price = schedule_data.get("base_price", 0)
        
        # Calculate total price: split seat list by comma and multiply by base price
        seats = [s.strip() for s in str(seat_number).split(",") if s.strip()]
        total_price = base_price * len(seats)

        # Create new booking
        booking_id = str(uuid.uuid4())
        new_booking = Booking(
            id=booking_id,
            schedule_id=schedule_id,
            customer_name=customer_name,
            seat_number=seat_number,
            total_price=total_price,
            status='PENDING'
        )

        db.session.add(new_booking)
        db.session.commit()

        # Prepare payload for RabbitMQ
        booking_payload = {
            "booking_id": booking_id,
            "schedule_id": schedule_id,
            "customer_name": customer_name,
            "seat_number": seat_number,
            "total_price": total_price,
            "movie_title": schedule_data.get("movie_title"),
            "showtime": schedule_data.get("showtime"),
            "studio": schedule_data.get("studio")
        }

        # Publish booking.created event to RabbitMQ
        publish_booking_created(booking_payload)

        return jsonify(new_booking.to_dict()), 201

    except requests.exceptions.RequestException as e:
        return jsonify({"error": f"Communication with Schedule Service failed: {str(e)}"}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/bookings/<booking_id>/status', methods=['PUT'])
def update_booking_status(booking_id):
    data = request.get_json() or {}
    new_status = data.get("status")

    if not new_status:
        return jsonify({"error": "Missing status field"}), 400

    try:
        booking = Booking.query.get(booking_id)
        if not booking:
            return jsonify({"error": "Booking not found"}), 404

        booking.status = new_status
        db.session.commit()
        return jsonify(booking.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.getenv("BOOKING_PORT", 8002))
    app.run(host='0.0.0.0', port=port, debug=True)
