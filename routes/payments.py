from flask import Blueprint, request, jsonify
from db.connection import get_conn

payments_bp = Blueprint('payments', __name__, url_prefix='/payments')

@payments_bp.route('/', methods=['GET'])
def list_payments():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT PaymentID, BookingID, Amount, PaymentDate, MethodID, EmployeeID FROM Payments")
    rows = cur.fetchall()
    cur.close(); conn.close()
    out=[]
    for r in rows:
        out.append({
            "PaymentID": r[0], "BookingID": r[1], "Amount": float(r[2]),
            "PaymentDate": str(r[3]), "MethodID": r[4], "EmployeeID": r[5]
        })
    return jsonify(out)

@payments_bp.route('/', methods=['POST'])
def create_payment():
    data = request.json
    required = ["BookingID","Amount","PaymentDate","MethodID","EmployeeID"]
    for k in required:
        if k not in data: return {"message":f"{k} required"}, 400
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO Payments (BookingID, Amount, PaymentDate, MethodID, EmployeeID) VALUES (%s,%s,%s,%s,%s)",
                (data['BookingID'], data['Amount'], data['PaymentDate'], data['MethodID'], data['EmployeeID']))
    pid = cur.lastrowid
    cur.close(); conn.close()
    return {"message":"Payment recorded","PaymentID": pid}, 201

    