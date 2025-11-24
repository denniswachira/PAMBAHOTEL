from flask import Blueprint, request, jsonify
from db.connection import get_conn

employees_bp = Blueprint('employees', __name__, url_prefix='/employees')

@employees_bp.route('/', methods=['GET'])
def list_employees():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""
        SELECT e.EmployeeID, e.FirstName, e.LastName, er.RoleName, e.HireDate
        FROM Employees e
        JOIN EmployeeRoles er ON e.RoleID = er.RoleID
    """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    out = []
    for r in rows:
        out.append({
            "EmployeeID": r[0], "FirstName": r[1], "LastName": r[2], "RoleName": r[3], "HireDate": str(r[4])
        })
    return jsonify(out)

@employees_bp.route('/<int:emp_id>', methods=['GET'])
def get_employee(emp_id):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT EmployeeID, FirstName, LastName, RoleID, HireDate FROM Employees WHERE EmployeeID=%s", (emp_id,))
    r = cur.fetchone()
    cur.close(); conn.close()
    if not r: return {"message":"Employee not found"}, 404
    return jsonify({"EmployeeID":r[0], "FirstName": r[1], "LastName": r[2], "RoleID": r[3], "HireDate": str(r[4])})

@employees_bp.route('/', methods=['POST'])
def create_employee():
    data = request.json
    required = ["FirstName","LastName","RoleID","HireDate"]
    for k in required:
        if k not in data:
            return {"message":f"{k} required"}, 400
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT INTO Employees (FirstName, LastName, RoleID, HireDate) VALUES (%s,%s,%s,%s)",
                (data['FirstName'], data['LastName'], data['RoleID'], data['HireDate']))
    emp_id = cur.lastrowid
    cur.close(); conn.close()
    return {"message":"Employee created","EmployeeID": emp_id}, 201

@employees_bp.route('/<int:emp_id>', methods=['PUT'])
def update_employee(emp_id):
    data = request.json
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT EmployeeID FROM Employees WHERE EmployeeID=%s", (emp_id,))
    if not cur.fetchone():
        cur.close(); conn.close()
        return {"message":"Employee not found"}, 404
    cur.execute("UPDATE Employees SET FirstName=%s, LastName=%s, RoleID=%s, HireDate=%s WHERE EmployeeID=%s",
                (data.get('FirstName'), data.get('LastName'), data.get('RoleID'), data.get('HireDate'), emp_id))
    cur.close(); conn.close()
    return {"message":"Employee updated"}

@employees_bp.route('/<int:emp_id>', methods=['DELETE'])
def delete_employee(emp_id):
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM Employees WHERE EmployeeID=%s", (emp_id,))
    deleted = cur.rowcount
    cur.close(); conn.close()
    if deleted:
        return {"message":"Employee deleted"}
    return {"message":"Employee not found"}, 404

    