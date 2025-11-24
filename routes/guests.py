from flask import Blueprint, request, jsonify
from db.connection import get_conn

guests_bp = Blueprint('guests', __name__, url_prefix='/guests')

@guests_bp.route('/', methods=['GET'])
def list_guests():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT GuestID, FirstName, LastName, Address, Phone, Email FROM Guests")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    guests = []
    for r in rows:
        guests.append({
            "GuestID": r[0], "FirstName": r[1], "LastName": r[2],
            "Address": r[3], "Phone": r[4], "Email": r[5]
        })
    return jsonify(guests)

@guests_bp.route('/<int:guest_id>', methods=['GET'])
def get_guest(guest_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT GuestID, FirstName, LastName, Address, Phone, Email FROM Guests WHERE GuestID=%s", (guest_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return jsonify({"message":"Guest not found"}), 404
    return jsonify({
        "GuestID": row[0], "FirstName": row[1], "LastName": row[2],
        "Address": row[3], "Phone": row[4], "Email": row[5]
    })

@guests_bp.route('/', methods=['POST'])
def create_guest():
    data = request.json
    required = ["FirstName", "LastName"]
    for k in required:
        if k not in data:
            return {"message": f"{k} is required"}, 400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO Guests (FirstName, LastName, Address, Phone, Email) VALUES (%s,%s,%s,%s,%s)",
        (data.get("FirstName"), data.get("LastName"), data.get("Address"), data.get("Phone"), data.get("Email"))
    )
    guest_id = cur.lastrowid
    cur.close()
    conn.close()
    return jsonify({"message":"Guest created","GuestID": guest_id}), 201

@guests_bp.route('/<int:guest_id>', methods=['PUT'])
def update_guest(guest_id):
    data = request.json
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT GuestID FROM Guests WHERE GuestID=%s", (guest_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return {"message":"Guest not found"}, 404
    cur.execute(
        "UPDATE Guests SET FirstName=%s, LastName=%s, Address=%s, Phone=%s, Email=%s WHERE GuestID=%s",
        (data.get("FirstName"), data.get("LastName"), data.get("Address"), data.get("Phone"), data.get("Email"), guest_id)
    )
    cur.close()
    conn.close()
    return {"message":"Guest updated"}

@guests_bp.route('/<int:guest_id>', methods=['DELETE'])
def delete_guest(guest_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM Guests WHERE GuestID=%s", (guest_id,))
    deleted = cur.rowcount
    cur.close()
    conn.close()
    if deleted:
        return {"message":"Guest deleted"}
    return {"message":"Guest not found"}, 404