import os
import threading
from flask import Flask, jsonify, request
from models import db, Seat, init_db
from consumer import start_consumer

app = Flask(__name__)
init_db(app)

@app.route('/seats', methods=['GET'])
def get_seats():
    schedule_id = request.args.get('schedule_id', type=int)
    try:
        if schedule_id:
            seats = Seat.query.filter_by(schedule_id=schedule_id).all()
        else:
            seats = Seat.query.all()
        return jsonify([s.to_dict() for s in seats]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/seats/check', methods=['GET'])
def check_seats():
    schedule_id = request.args.get('schedule_id', type=int)
    seats_str = request.args.get('seats', type=str) # e.g. "A1,A2"
    
    if not schedule_id or not seats_str:
        return jsonify({"error": "Missing schedule_id or seats parameter"}), 400

    try:
        seats_list = [s.strip() for s in seats_str.split(",") if s.strip()]
        
        # Query matching seats
        matching_seats = Seat.query.filter(
            Seat.schedule_id == schedule_id,
            Seat.seat_number.in_(seats_list)
        ).all()
        
        # Check if all seats exist and are AVAILABLE
        if len(matching_seats) != len(seats_list):
            return jsonify({"available": False, "message": "Some requested seats do not exist"}), 200
            
        unavailable = [s.seat_number for s in matching_seats if s.status != 'AVAILABLE']
        if unavailable:
            return jsonify({
                "available": False, 
                "message": f"Seats {', '.join(unavailable)} are already taken"
            }), 200

        return jsonify({"available": True, "message": "All seats are available"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Start RabbitMQ consumer thread
    print("[*] Starting Seat Management Service Consumer Thread...")
    threading.Thread(target=start_consumer, args=(app,), daemon=True).start()

    port = int(os.getenv("SEAT_PORT", 8004))
    app.run(host='0.0.0.0', port=port, debug=True, use_reloader=False)
