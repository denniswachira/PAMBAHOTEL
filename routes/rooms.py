from flask import Blueprint, request, jsonify
from db.connection import get_conn
from datetime import datetime
from pymysql import Error as PyMySQLError
import sys

rooms_bp = Blueprint('rooms', __name__, url_prefix='/rooms')

# --- Helper Functions for Booking Logic (Used by app.py) ---

def find_available_room_and_price(conn, room_type_id, check_in_date, check_out_date):
    """
    Finds the first available room of a given type that is not booked
    during the specified date range. Returns a dictionary with room and price details.
    """
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)

        # 1. Calculate Nights
        check_in = datetime.strptime(check_in_date, '%Y-%m-%d').date()
        check_out = datetime.strptime(check_out_date, '%Y-%m-%d').date()
        nights = (check_out - check_in).days
        
        if nights <= 0:
            return None # Invalid date range

        # 2. Find any room of the required type that is currently 'Available'
        #    AND is not covered by any existing 'Confirmed' or 'Checked-In' booking.
        query = """
            SELECT
                R.RoomNumber,
                RT.PricePerNight,
                %s AS Nights
            FROM
                Rooms R
            JOIN
                RoomType RT ON R.TypeID = RT.TypeID
            WHERE
                R.TypeID = %s
                AND R.Status = 'Available'
                AND R.RoomNumber NOT IN (
                    SELECT RoomNumber FROM Bookings
                    WHERE
                        Status IN ('Confirmed', 'Checked-In')
                        AND CheckinDate < %s AND CheckoutDate > %s
                )
            LIMIT 1
        """
        cursor.execute(query, (nights, room_type_id, check_out_date, check_in_date))
        room_data = cursor.fetchone()
        
        # Add nights to the result dictionary for app.py calculation
        if room_data:
            room_data['Nights'] = nights
        
        return room_data

    except PyMySQLError as err:
        print(f"✗ Database Error in find_available_room_and_price: {err}", file=sys.stderr)
        return None
    finally:
        if cursor: cursor.close()

def update_room_status(conn, room_number, new_status):
    """Updates the status of a specific room."""
    cursor = None
    try:
        cursor = conn.cursor()
        query = "UPDATE Rooms SET Status = %s WHERE RoomNumber = %s"
        cursor.execute(query, (new_status, room_number))
        conn.commit()
        return True
    except PyMySQLError as err:
        print(f"✗ Database Error in update_room_status: {err}", file=sys.stderr)
        return False
    finally:
        if cursor: cursor.close()


# --- Existing CRUD Routes (Keeping the structure simple) ---

@rooms_bp.route('/', methods=['GET'])
def list_rooms():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        SELECT r.RoomNumber, r.TypeID, rt.Name, r.Status, rt.PricePerNight, rt.Capacity
        FROM Rooms r
        JOIN RoomType rt ON r.TypeID = rt.TypeID
    """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    out = []
    for r in rows:
        out.append({
            "RoomNumber": r[0], "TypeID": r[1], "TypeName": r[2], "Status": r[3],
            "PricePerNight": float(r[4]), "Capacity": r[5]
        })
    return jsonify(out)

@rooms_bp.route('/<room_number>', methods=['GET'])
def get_room(room_number):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        SELECT r.RoomNumber, r.TypeID, rt.Name, r.Status, rt.PricePerNight, rt.Capacity
        FROM Rooms r
        JOIN RoomType rt ON r.TypeID = rt.TypeID
        WHERE r.RoomNumber=%s
    """, (room_number,))
    r = cur.fetchone()
    cur.close(); conn.close()
    if not r: return {"message":"Room not found"}, 404
    return jsonify({
        "RoomNumber": r[0], "TypeID": r[1], "TypeName": r[2], "Status": r[3],
        "PricePerNight": float(r[4]), "Capacity": r[5]
    })

@rooms_bp.route('/', methods=['POST'])
def create_room():
    data = request.json
    required = ["RoomNumber", "TypeID"]
    for k in required:
        if k not in data:
            return {"message": f"{k} is required"}, 400
    conn = get_conn(); cur = conn.cursor()
    try:
        cur.execute("INSERT INTO Rooms (RoomNumber, TypeID, Status) VALUES (%s,%s,%s)",
                    (data['RoomNumber'], data['TypeID'], data.get('Status','Available')))
        conn.commit()
    except Exception as e:
        cur.close(); conn.close()
        return {"message":"Error creating room", "error": str(e)}, 400
    cur.close(); conn.close()
    return {"message":"Room created"}, 201

@rooms_bp.route('/<room_number>', methods=['PUT'])
def update_room(room_number):
    data = request.json
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT RoomNumber FROM Rooms WHERE RoomNumber=%s", (room_number,))
    if not cur.fetchone():
        cur.close(); conn.close()
        return {"message":"Room not found"}, 404
    cur.execute("UPDATE Rooms SET TypeID=%s, Status=%s WHERE RoomNumber=%s",
                (data.get("TypeID"), data.get("Status"), room_number))
    cur.close(); conn.close()
    return {"message":"Room updated"}

@rooms_bp.route('/<room_number>', methods=['DELETE'])
def delete_room(room_number):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM Rooms WHERE RoomNumber=%s", (room_number,))
    deleted = cur.rowcount
    cur.close(); conn.close()
    if deleted:
        return {"message":"Room deleted"}
    return {"message":"Room not found"}, 404