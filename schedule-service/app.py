import os
from flask import Flask, jsonify, request
from models import db, Schedule, init_db

app = Flask(__name__)
init_db(app)

@app.route('/schedules', methods=['GET'])
def get_schedules():
    try:
        schedules = Schedule.query.all()
        return jsonify([s.to_dict() for s in schedules]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/schedules/<int:schedule_id>', methods=['GET'])
def get_schedule(schedule_id):
    try:
        schedule = Schedule.query.get(schedule_id)
        if not schedule:
            return jsonify({"error": "Schedule not found"}), 404
        return jsonify(schedule.to_dict()), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/schedules', methods=['POST'])
def create_schedule():
    data = request.get_json() or {}
    movie_title = data.get("movie_title")
    showtime = data.get("showtime")
    studio = data.get("studio")
    base_price = data.get("base_price")

    if not all([movie_title, showtime, studio, base_price]):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        new_schedule = Schedule(
            movie_title=movie_title,
            showtime=showtime,
            studio=studio,
            base_price=base_price
        )
        db.session.add(new_schedule)
        db.session.commit()
        return jsonify(new_schedule.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.getenv("SCHEDULE_PORT", 8001))
    # Run server
    app.run(host='0.0.0.0', port=port, debug=True)
