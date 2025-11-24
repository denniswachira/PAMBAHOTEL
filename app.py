from flask import Flask, jsonify, render_template, request, redirect, url_for, session, flash
from flask_cors import CORS
from functools import wraps
from configs.config import Config
from db.connection import get_conn
from pymysql import Error as PyMySQLError
import sys 
import traceback 
import os

# import blueprints (API Routes)
from routes.guests import guests_bp
from routes.rooms import rooms_bp
from routes.employees import employees_bp
from routes.services import services_bp
from routes.bookings import bookings_bp
from routes.serviceorders import serviceorders_bp
from routes.payments import payments_bp
from routes.reports import reports_bp
from routes.rooms import find_available_room_and_price, update_room_status # Import helper functions

# --- SECURITY DECORATOR ---
def admin_required(f):
    """Decorator to protect admin routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session or session.get('role') != 'Manager':
            flash('Please log in to access the dashboard.', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# --- APPLICATION SETUP ---

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.secret_key = Config.SECRET_KEY 
    CORS(app)
    
    # Register API Blueprints
    app.register_blueprint(guests_bp)
    app.register_blueprint(rooms_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(services_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(serviceorders_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(reports_bp)
    
    # --- PUBLIC FRONT-END ROUTES ---
    
    @app.route('/home')
    @app.route('/')
    def home():
        return render_template('home.html')

    # NEW: POST route to handle booking form submission
    @app.route('/bookings', methods=['GET', 'POST'])
    def bookings_page():
        # If the request method is GET, just render the form page (which is currently unused)
        if request.method == 'GET':
            return render_template('bookings.html')

        # --- POST Logic (Booking Submission) ---
        if request.method == 'POST':
            # Data comes from the booking modal form (which submits to this route)
            data = request.form
            
            # Basic validation
            if not all(key in data for key in ['firstName', 'lastName', 'email', 'checkIn', 'checkOut', 'roomType']):
                flash('Missing required booking fields.', 'error')
                return redirect(url_for('home'))

            conn = None
            cursor = None
            try:
                conn = get_conn()
                cursor = conn.cursor()

                # 1. Check Availability and Get Price
                room_type_id = int(data['roomType'])
                available_room_data = find_available_room_and_price(conn, room_type_id, data['checkIn'], data['checkOut'])
                
                if available_room_data:
                    room_number = available_room_data['RoomNumber']
                    total_price = available_room_data['PricePerNight'] * (available_room_data['Nights'])
                    
                    # 2. Register New Guest
                    guest_query = """
                        INSERT INTO Guests (FirstName, LastName, Email, Phone, Address) 
                        VALUES (%s, %s, %s, %s, %s)
                    """
                    # Note: Using data['phone'] from the form
                    cursor.execute(guest_query, (
                        data['firstName'], data['lastName'], data['email'], 
                        data.get('phone'), data.get('address', 'Online Booking')
                    ))
                    guest_id = cursor.lastrowid
                    
                    # 3. Create Booking
                    booking_query = """
                        INSERT INTO Bookings (GuestID, RoomNumber, CheckinDate, CheckoutDate, TotalPrice, Status)
                        VALUES (%s, %s, %s, %s, %s, 'Confirmed')
                    """
                    cursor.execute(booking_query, (
                        guest_id, room_number, data['checkIn'], data['checkOut'], total_price
                    ))
                    booking_id = cursor.lastrowid
                    
                    # 4. Update Room Status (Mark as occupied during these dates)
                    update_room_status(conn, room_number, 'Occupied')

                    flash(f'Booking #{booking_id} confirmed for Room {room_number}! Total: KES {total_price:,.2f}', 'success')
                    return redirect(url_for('home'))
                else:
                    flash('No rooms of that type are available for the selected dates.', 'error')
                    return redirect(url_for('home'))

            except PyMySQLError as err:
                flash(f"Booking Failed: Database Error. Check logs.", 'error')
                app.logger.error(f"MySQL Error during booking: {err}")
                return redirect(url_for('home'))
            except Exception as e:
                flash(f"Booking Failed: An unexpected error occurred. {str(e)}", 'error')
                app.logger.error(f"Unexpected Error during booking: {e}")
                return redirect(url_for('home'))
            finally:
                if cursor: cursor.close()
                if conn: conn.close()
        
        # Fallback render (should ideally not be reached via POST)
        return render_template('bookings.html')
    
    @app.route('/rooms')
    def rooms_page():
        # TEMPORARY STATIC ROOMS DATA for layout testing
        rooms_data = [
            {"RoomNumber": "101", "TypeName": "Single", "PricePerNight": 3000.00, "Capacity": 1, "Status": "Available"},
            {"RoomNumber": "205", "TypeName": "Double", "PricePerNight": 10000.00, "Capacity": 2, "Status": "Occupied"},
            {"RoomNumber": "301", "TypeName": "Suite", "PricePerNight": 15000.00, "Capacity": 5, "Status": "Available"},
        ]
        return render_template('rooms.html', rooms=rooms_data)

    @app.route('/about')
    def about_page():
        return render_template('about.html')
        
    @app.route('/ping')
    def ping():
        """Health check endpoint."""
        return jsonify({'status': 'ok', 'message': 'Pamba Hotel API is running.'})
    
    # --- ADMIN ROUTES ---

    @app.route('/admin/login', methods=['GET', 'POST'])
    def admin_login():
        if request.method == 'POST':
            # Login logic here (using the PyMySQL error trap)
            username = request.form['username']
            password = request.form['password']
            
            conn = None
            cursor = None
            try:
                conn = get_conn()
                cursor = conn.cursor(dictionary=True) # DictCursor for easy key access
                
                query = "SELECT Username, Role FROM AdminUsers WHERE Username = %s AND PasswordHash = %s"
                cursor.execute(query, (username, password))
                user = cursor.fetchone()

                if user:
                    session['logged_in'] = True
                    session['username'] = user['Username']
                    session['role'] = user['Role']
                    flash(f'Welcome, {user["Username"]}! You are logged in.', 'success')
                    return redirect(url_for('admin_dashboard'))
                else:
                    flash('Invalid username or password.', 'error')
                    
            except PyMySQLError as err:
                flash(f"Database Query Error: {err.args[1]}", 'error')
                app.logger.error(f"MySQL Error during login: {err}")
            except Exception as e:
                flash(f"An unexpected error occurred: {str(e)}", 'error')
            finally:
                if cursor: cursor.close()
                if conn: conn.close()
                
        # For GET request or failed POST, render the login page
        return render_template('admin/login.html', active_page='admin_login')


    @app.route('/admin/dashboard')
    @admin_required
    def admin_dashboard():
        # This will eventually pull real stats from the database
        stats = {
            'total_rooms': 50,
            'active_bookings': 7,
            'new_guests': 3,
            'revenue_today': 'KES 120,000'
        }
        return render_template('admin/dashboard.html', stats=stats)


    @app.route('/admin/logout')
    def admin_logout():
        session.pop('logged_in', None)
        session.pop('username', None)
        session.pop('role', None)
        flash('You have been logged out.', 'success')
        return redirect(url_for('home'))

    
    # --- ADMIN MANAGEMENT PLACEHOLDER ROUTES ---
    
    @app.route('/admin/manage/rooms')
    @admin_required
    def manage_rooms():
        return render_template('admin/manage_rooms.html', rooms=[]) 

    @app.route('/admin/manage/bookings')
    @admin_required
    def manage_bookings():
        return render_template('admin/manage_bookings.html', bookings=[]) 
        
    @app.route('/admin/manage/employees')
    @admin_required
    def manage_employees():
        return render_template('admin/manage_employees.html', employees=[])
        
    # --- ERROR HANDLING ---

    @app.errorhandler(500)
    def internal_error(e):
        app.logger.exception("Unhandled exception")
        return "Internal server error (see server logs)", 500
    
    # --- END OF APP.PY ---
    
    return app

if __name__ == '__main__':
    # create app and print diagnostics before run
    app = create_app()
    HOST = '127.0.0.1'  
    PORT = 5000
    print(f"Starting Flask app PID={os.getpid()} on http://{HOST}:{PORT}")
    try:
        app.run(debug=True, host=HOST, port=PORT)
    except Exception:
        traceback.print_exc()