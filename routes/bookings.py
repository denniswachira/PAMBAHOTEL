from flask import Blueprint, request, jsonify
from db.connection import get_conn
from datetime import datetime

bookings_bp = Blueprint('bookings', __name__, url_prefix='/bookings')

@bookings_bp.route('/', methods=['GET'])
def list_bookings():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""SELECT BookingID, GuestID, RoomNumber, CheckinDate, CheckoutDate, TotalPrice, Status FROM Bookings""")
    rows = cur.fetchall()
    cur.close(); conn.close()
    out=[]
    for r in rows:
        out.append({
            "BookingID": r[0], "GuestID": r[1], "RoomNumber": r[2],
            "CheckinDate": str(r[3]), "CheckoutDate": str(r[4]),
            "TotalPrice": float(r[5]) if r[5] else None, "Status": r[6]
        })
    return jsonify(out)

@bookings_bp.route('/<int:bid>', methods=['GET'])
def get_booking(bid):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT BookingID, GuestID, RoomNumber, CheckinDate, CheckoutDate, TotalPrice, Status FROM Bookings WHERE BookingID=%s", (bid,))
    r = cur.fetchone()
    cur.close(); conn.close()
    if not r: return {"message":"Booking not found"}, 404
    return jsonify({
        "BookingID": r[0], "GuestID": r[1], "RoomNumber": r[2],
        "CheckinDate": str(r[3]), "CheckoutDate": str(r[4]),
        "TotalPrice": float(r[5]) if r[5] else None, "Status": r[6]
    })

@bookings_bp.route('/', methods=['POST'])
def create_booking():
    data = request.json
    required = ["GuestID","RoomNumber","CheckinDate","CheckoutDate"]
    for k in required:
        if k not in data: return {"message":f"{k} required"}, 400
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO Bookings (GuestID, RoomNumber, CheckinDate, CheckoutDate, TotalPrice, Status) VALUES (%s,%s,%s,%s,%s,%s)",
                (data['GuestID'], data['RoomNumber'], data['CheckinDate'], data['CheckoutDate'],
                 data.get('TotalPrice'), data.get('Status','Confirmed')))
    bid = cur.lastrowid
    cur.close(); conn.close()
    return {"message":"Booking created","BookingID": bid}, 201

@bookings_bp.route('/<int:bid>', methods=['PUT'])
def update_booking(bid):
    data = request.json
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT BookingID FROM Bookings WHERE BookingID=%s", (bid,))
    if not cur.fetchone():
        cur.close(); conn.close(); return {"message":"Booking not found"}, 404
    cur.execute("UPDATE Bookings SET GuestID=%s, RoomNumber=%s, CheckinDate=%s, CheckoutDate=%s, TotalPrice=%s, Status=%s WHERE BookingID=%s",
                (data.get('GuestID'), data.get('RoomNumber'), data.get('CheckinDate'), data.get('CheckoutDate'), data.get('TotalPrice'), data.get('Status'), bid))
    cur.close(); conn.close()
    return {"message":"Booking updated"}

@bookings_bp.route('/<int:bid>', methods=['DELETE'])
def delete_booking(bid):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM Bookings WHERE BookingID=%s", (bid,))
    deleted = cur.rowcount
    cur.close(); conn.close()
    if deleted: return {"message":"Booking deleted"}
    return {"message":"Booking not found"}, 404