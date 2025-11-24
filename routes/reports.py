from flask import Blueprint, jsonify
from db.connection import get_conn

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')

@reports_bp.route('/booking/<int:booking_id>', methods=['GET'])
def booking_summary(booking_id):
    conn = get_conn(); cur = conn.cursor()
    query = """
        SELECT
            B.BookingID, G.FirstName, G.LastName, B.TotalPrice,
            IFNULL(SUM(SO.ChargeAmount), 0) AS TotalServiceCharge,
            B.TotalPrice + IFNULL(SUM(SO.ChargeAmount), 0) AS GrandTotalBill,
            IFNULL(SUM(P.Amount), 0) AS TotalPaid,
            (B.TotalPrice + IFNULL(SUM(SO.ChargeAmount), 0)) - IFNULL(SUM(P.Amount), 0) AS OutstandingBalance
        FROM Bookings B
        JOIN Guests G ON B.GuestID = G.GuestID
        LEFT JOIN ServiceOrders SO ON B.BookingID = SO.BookingID
        LEFT JOIN Payments P ON B.BookingID = P.BookingID
        WHERE B.BookingID = %s
        GROUP BY B.BookingID, G.FirstName, G.LastName, B.TotalPrice
    """
    cur.execute(query, (booking_id,))
    r = cur.fetchone()
    cur.close(); conn.close()
    if not r: return {"message":"Booking not found"}, 404
    return jsonify({
        "BookingID": r[0],
        "GuestName": f"{r[1]} {r[2]}",
        "RoomCharge": float(r[3]) if r[3] else 0.0,
        "ServiceCharge": float(r[4]),
        "TotalBill": float(r[5]) if r[5] else 0.0,
        "TotalPaid": float(r[6]),
        "OutstandingBalance": float(r[7])
    })

@reports_bp.route('/employee-payments', methods=['GET'])
def employee_payments():
    conn = get_conn(); cur = conn.cursor()
    query = """
        SELECT
            E.EmployeeID, E.FirstName, E.LastName, ER.RoleName, PM.MethodName,
            COUNT(P.PaymentID) AS TotalPaymentsCount,
            IFNULL(SUM(P.Amount),0) AS TotalRevenueProcessed
        FROM Payments P
        JOIN Employees E ON P.EmployeeID = E.EmployeeID
        JOIN EmployeeRoles ER ON E.RoleID = ER.RoleID
        JOIN PaymentMethods PM ON P.MethodID = PM.MethodID
        GROUP BY E.EmployeeID, E.FirstName, E.LastName, ER.RoleName, PM.MethodName
        ORDER BY TotalRevenueProcessed DESC
    """
    cur.execute(query)
    rows = cur.fetchall()
    cur.close(); conn.close()
    out=[]
    for r in rows:
        out.append({
            "EmployeeID": r[0], "FirstName": r[1], "LastName": r[2], "EmployeeRole": r[3],
            "PaymentMethod": r[4], "TotalPaymentsCount": int(r[5]), "TotalRevenueProcessed": float(r[6])
        })
    return jsonify(out)

@reports_bp.route('/monthly-roomperformance', methods=['GET'])
def monthly_room_performance():
    conn = get_conn(); cur = conn.cursor()
    query = """
    WITH MonthlyRoomNights AS (
        SELECT
            B.BookingID,
            YEAR(B.CheckinDate) AS BookingYear,
            MONTH(B.CheckinDate) AS BookingMonth,
            R.TypeID,
            DATEDIFF(B.CheckoutDate, B.CheckinDate) AS NightsStayed
        FROM Bookings B
        JOIN Rooms R ON B.RoomNumber = R.RoomNumber
        WHERE B.Status NOT IN ('Canceled')
    )
    SELECT
        MRN.BookingYear, MRN.BookingMonth, RT.Name AS RoomTypeName,
        COUNT(MRN.BookingID) AS TotalBookingsCount,
        SUM(MRN.NightsStayed) AS TotalNightsBooked,
        RT.PricePerNight,
        IFNULL(SUM(B.TotalPrice), 0) AS TotalRoomRevenue
    FROM MonthlyRoomNights MRN
    JOIN Bookings B ON MRN.BookingID = B.BookingID
    JOIN RoomType RT ON MRN.TypeID = RT.TypeID
    GROUP BY MRN.BookingYear, MRN.BookingMonth, RT.Name, RT.PricePerNight
    ORDER BY MRN.BookingYear ASC, MRN.BookingMonth ASC, TotalRoomRevenue DESC
    """
    cur.execute(query)
    rows = cur.fetchall()
    cur.close(); conn.close()
    out = []
    for r in rows:
        out.append({
            "Year": int(r[0]), "Month": int(r[1]), "RoomType": r[2],
            "TotalBookings": int(r[3]), "TotalNightsBooked": int(r[4]),
            "PricePerNight": float(r[5]), "TotalRoomRevenue": float(r[6])
        })
    return jsonify(out)
    