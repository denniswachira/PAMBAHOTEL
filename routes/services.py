from flask import Blueprint, request, jsonify
from db.connection import get_conn

services_bp = Blueprint('services', __name__, url_prefix='/services')

@services_bp.route('/', methods=['GET'])
def list_services():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT s.ServiceID, s.Name, sc.CategoryName, s.Price FROM Services s JOIN ServiceCategories sc ON s.CategoryID = sc.CategoryID")
    rows = cur.fetchall()
    cur.close(); conn.close()
    out = []
    for r in rows:
        out.append({"ServiceID": r[0], "Name": r[1], "Category": r[2], "Price": float(r[3])})
    return jsonify(out)

@services_bp.route('/<int:sid>', methods=['GET'])
def get_service(sid):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT ServiceID, Name, CategoryID, Price FROM Services WHERE ServiceID=%s", (sid,))
    r = cur.fetchone()
    cur.close(); conn.close()
    if not r: return {"message":"Service not found"}, 404
    return jsonify({"ServiceID": r[0], "Name": r[1], "CategoryID": r[2], "Price": float(r[3])})

@services_bp.route('/', methods=['POST'])
def create_service():
    data = request.json
    required = ["Name","CategoryID","Price"]
    for k in required:
        if k not in data: return {"message":f"{k} required"}, 400
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO Services (Name, CategoryID, Price) VALUES (%s,%s,%s)",
                (data['Name'], data['CategoryID'], data['Price']))
    sid = cur.lastrowid
    cur.close(); conn.close()
    return {"message":"Service created","ServiceID": sid}, 201

@services_bp.route('/<int:sid>', methods=['PUT'])
def update_service(sid):
    data = request.json
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT ServiceID FROM Services WHERE ServiceID=%s", (sid,))
    if not cur.fetchone():
        cur.close(); conn.close(); return {"message":"Service not found"}, 404
    cur.execute("UPDATE Services SET Name=%s, CategoryID=%s, Price=%s WHERE ServiceID=%s",
                (data.get('Name'), data.get('CategoryID'), data.get('Price'), sid))
    cur.close(); conn.close()
    return {"message":"Service updated"}

@services_bp.route('/<int:sid>', methods=['DELETE'])
def delete_service(sid):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM Services WHERE ServiceID=%s", (sid,))
    deleted = cur.rowcount
    cur.close(); conn.close()
    if deleted: return {"message":"Service deleted"}
    return {"message":"Service not found"}, 404
    