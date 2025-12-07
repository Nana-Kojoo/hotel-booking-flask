import os
import secrets
from datetime import date, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename

from config import Config
from forms import BookingForm, RoomForm, LoginForm, BookingStatusForm, PaymentInitiateForm
from models import db, Room, Booking, Admin


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_IMAGE_EXTENSIONS


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)

    login_manager = LoginManager(app)
    login_manager.login_view = "admin_login"

    @login_manager.user_loader
    def load_user(user_id):
        return Admin.query.get(int(user_id))

    @app.context_processor
    def inject_globals():
        return {"today": date.today()}

    @app.route("/")
    def home():
        return redirect(url_for("rooms"))

    @app.route("/rooms")
    def rooms():
        query = Room.query
        room_type = request.args.get("type")
        max_price = request.args.get("max_price", type=float)
        status = request.args.get("status")

        if room_type:
            query = query.filter_by(type=room_type)
        if status:
            query = query.filter_by(status=status)
        if max_price is not None:
            query = query.filter(Room.price <= max_price)

        rooms_data = query.order_by(Room.price.asc()).all()
        types = ["Single", "Double", "Suite", "Family", "Deluxe"]
        return render_template("rooms.html", rooms=rooms_data, types=types)

    @app.route("/room/<int:room_id>")
    def room_detail(room_id):
        room = Room.query.get_or_404(room_id)
        return render_template("room_detail.html", room=room)

    @app.route("/book/<int:room_id>", methods=["GET", "POST"])
    def book_room(room_id):
        room = Room.query.get_or_404(room_id)
        form = BookingForm()

        if form.validate_on_submit():
            check_in = form.check_in.data
            duration_hours = int(form.duration_hours.data)
            days = duration_hours / 24
            check_out = check_in + timedelta(days=days)
            payment_method = form.payment_method.data
            blocks = max(1, int(duration_hours / 24))
            total_amount = room.price * blocks

            if not room.is_available_for_dates(check_in, check_out):
                flash("Room is not available for the selected dates.", "danger")
                return redirect(url_for("book_room", room_id=room_id))

            payment_status = "Unpaid"
            payment_reference = None
            if payment_method == "Online":
                payment_status = "Pending Payment"

            booking = Booking(
                room_id=room.id,
                name=form.name.data,
                phone=form.phone.data,
                email=form.email.data,
                check_in=check_in,
                check_out=check_out,
                duration_hours=duration_hours,
                status="Pending",
                payment_method=payment_method,
                payment_status=payment_status,
                payment_reference=payment_reference,
            )
            db.session.add(booking)
            room.status = "Booked"
            db.session.commit()
            if payment_method == "Online":
                flash("Booking created. Continue to payment.", "info")
                return redirect(url_for("payment", booking_id=booking.id))

            flash("Booking submitted successfully!", "success")
            return render_template(
                "booking_confirm.html",
                booking=booking,
                room=room,
                duration_hours=duration_hours,
                blocks=blocks,
                total_amount=total_amount,
            )

        return render_template("booking_form.html", room=room, form=form)

    @app.route("/uploads/<filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    # Admin routes
    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        form = LoginForm()
        if form.validate_on_submit():
            admin = Admin.query.filter_by(username=form.username.data).first()
            if admin and admin.check_password(form.password.data):
                login_user(admin)
                flash("Logged in successfully.", "success")
                return redirect(url_for("admin_dashboard"))
            flash("Invalid username or password.", "danger")
        return render_template("admin/login.html", form=form)

    @app.route("/admin/logout")
    @login_required
    def admin_logout():
        logout_user()
        flash("Logged out.", "info")
        return redirect(url_for("admin_login"))

    @app.route("/admin/dashboard")
    @login_required
    def admin_dashboard():
        total_rooms = Room.query.count()
        available_rooms = Room.query.filter_by(status="Available").count()
        total_bookings = Booking.query.count()
        pending_bookings = Booking.query.filter_by(status="Pending").count()
        return render_template(
            "admin/dashboard.html",
            total_rooms=total_rooms,
            available_rooms=available_rooms,
            total_bookings=total_bookings,
            pending_bookings=pending_bookings,
        )

    @app.route("/admin/rooms")
    @login_required
    def admin_rooms():
        rooms_data = Room.query.order_by(Room.id.desc()).all()
        return render_template("admin/rooms.html", rooms=rooms_data)

    @app.route("/admin/add-room", methods=["GET", "POST"])
    @login_required
    def admin_add_room():
        form = RoomForm()
        if form.validate_on_submit():
            filename = None
            if form.image.data and allowed_file(form.image.data.filename):
                filename = secure_filename(form.image.data.filename)
                form.image.data.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

            room = Room(
                name=form.name.data,
                description=form.description.data,
                price=form.price.data,
                type=form.type.data,
                capacity=form.capacity.data,
                status=form.status.data,
                image_filename=filename,
            )
            db.session.add(room)
            db.session.commit()
            flash("Room created.", "success")
            return redirect(url_for("admin_rooms"))
        return render_template("admin/room_form.html", form=form, title="Add Room")

    @app.route("/admin/edit-room/<int:room_id>", methods=["GET", "POST"])
    @login_required
    def admin_edit_room(room_id):
        room = Room.query.get_or_404(room_id)
        form = RoomForm(obj=room)
        if form.validate_on_submit():
            if form.image.data and allowed_file(form.image.data.filename):
                filename = secure_filename(form.image.data.filename)
                form.image.data.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                room.image_filename = filename

            room.name = form.name.data
            room.description = form.description.data
            room.price = form.price.data
            room.type = form.type.data
            room.capacity = form.capacity.data
            room.status = form.status.data
            db.session.commit()
            flash("Room updated.", "success")
            return redirect(url_for("admin_rooms"))
        return render_template("admin/room_form.html", form=form, title="Edit Room")

    @app.route("/admin/delete-room/<int:room_id>", methods=["POST"])
    @login_required
    def admin_delete_room(room_id):
        room = Room.query.get_or_404(room_id)
        db.session.delete(room)
        db.session.commit()
        flash("Room deleted.", "info")
        return redirect(url_for("admin_rooms"))

    @app.route("/admin/bookings")
    @login_required
    def admin_bookings():
        bookings = Booking.query.order_by(Booking.created_at.desc()).all()
        status_form = BookingStatusForm()
        return render_template("admin/bookings.html", bookings=bookings, status_form=status_form)

    @app.route("/admin/booking/<int:booking_id>", methods=["GET", "POST"])
    @login_required
    def admin_booking_detail(booking_id):
        booking = Booking.query.get_or_404(booking_id)
        form = BookingStatusForm(obj=booking)
        if form.validate_on_submit():
            booking.status = form.status.data
            if booking.status in ["Cancelled", "Completed"]:
                # release room if booking not active anymore
                booking.room.status = "Available"
            elif booking.status == "Approved":
                booking.room.status = "Booked"
            db.session.commit()
            flash("Booking status updated.", "success")
            return redirect(url_for("admin_bookings"))
        return render_template("admin/booking_detail.html", booking=booking, form=form)

    @app.route("/payment/<int:booking_id>", methods=["GET", "POST"])
    def payment(booking_id):
        booking = Booking.query.get_or_404(booking_id)
        blocks = max(1, int(booking.duration_hours / 24))
        total_amount = booking.room.price * blocks
        form = PaymentInitiateForm(payer_phone=booking.phone)

        if form.validate_on_submit():
            booking.payment_method = "Online"
            booking.payment_status = "Paid"
            booking.payment_reference = secrets.token_hex(6)
            db.session.commit()
            flash("Payment successful.", "success")
            return render_template(
                "booking_confirm.html",
                booking=booking,
                room=booking.room,
                duration_hours=booking.duration_hours,
                blocks=blocks,
                total_amount=total_amount,
            )

        return render_template(
            "payment.html",
            booking=booking,
            room=booking.room,
            blocks=blocks,
            total_amount=total_amount,
            form=form,
        )

    @app.errorhandler(404)
    def not_found(error):
        return render_template("404.html"), 404

    return app


def seed_data(app):
    """Populate initial admin and rooms if database is empty."""
    with app.app_context():
        db.create_all()

        if not Admin.query.first():
            admin = Admin(username="admin")
            admin.set_password("admin123")
            db.session.add(admin)

        if Room.query.count() == 0:
            sample_rooms = [
                Room(
                    name="Cozy Single",
                    description="A compact single room perfect for solo travelers.",
                    price=80.00,
                    type="Single",
                    capacity=1,
                    status="Available",
                    image_filename=None,
                ),
                Room(
                    name="Deluxe Double",
                    description="Spacious room with a queen bed and city view.",
                    price=140.00,
                    type="Double",
                    capacity=2,
                    status="Available",
                    image_filename=None,
                ),
                Room(
                    name="Family Suite",
                    description="Two-bedroom suite ideal for families.",
                    price=220.00,
                    type="Family",
                    capacity=4,
                    status="Available",
                    image_filename=None,
                ),
            ]
            db.session.bulk_save_objects(sample_rooms)
        db.session.commit()


if __name__ == "__main__":
    flask_app = create_app()
    seed_data(flask_app)
    flask_app.run(host="0.0.0.0", port=5000, debug=True)
