from flask import Blueprint, request, jsonify
from db.connection import get_conn

serviceorders_bp = Blueprint('serviceorders', __name__, url_prefix='/serviceorders')

@serviceorders_bp.route('/', methods=['GET'])
def list_orders():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT ServiceOrderID, BookingID, ServiceID, Quantity, OrderDate, ChargeAmount FROM ServiceOrders")
    rows = cur.fetchall()
    cur.close(); conn.close()
    out=[]
    for r in rows:
        out.append({
            "ServiceOrderID": r[0], "BookingID": r[1], "ServiceID": r[2],
            "Quantity": r[3], "OrderDate": str(r[4]), "ChargeAmount": float(r[5])
        })
    return jsonify(out)

@serviceorders_bp.route('/', methods=['POST'])
def create_order():
    data = request.json
    required = ["BookingID","ServiceID","Quantity","ChargeAmount"]
    for k in required:
        if k not in data: return {"message": f"{k} required"}, 400
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO ServiceOrders (BookingID, ServiceID, Quantity, ChargeAmount) VALUES (%s,%s,%s,%s)",
                (data['BookingID'], data['ServiceID'], data['Quantity'], data['ChargeAmount']))
    sid = cur.lastrowid
    cur.close(); conn.close()
    return {"message":"Service order created","ServiceOrderID": sid}, 201

@serviceorders_bp.route('/<int:soid>', methods=['DELETE'])
def delete_order(soid):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM ServiceOrders WHERE ServiceOrderID=%s", (soid,))
    deleted = cur.rowcount
    cur.close(); conn.close()
    if deleted: return {"message":"Service order deleted"}
    return {"message":"Service order not found"}, 404
    