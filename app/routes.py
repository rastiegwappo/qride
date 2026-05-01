import os
from functools import wraps

import qrcode
from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .models import Admin, Driver, ScanHistory, db


main_bp = Blueprint("main", __name__)


def role_required(role):
    def decorator(func):
        @wraps(func)
        def wrapped(*args, **kwargs):
            if session.get("role") != role:
                flash("Unauthorized access.", "danger")
                return redirect(url_for("main.index"))
            return func(*args, **kwargs)

        return wrapped

    return decorator


def get_current_driver():
    driver_id = session.get("user_id")
    if session.get("role") != "driver" or not driver_id:
        return None
    return Driver.query.get(driver_id)


def generate_driver_qr(driver, app_root):
    qr_folder = os.path.join(app_root, "static", "qr_codes")
    os.makedirs(qr_folder, exist_ok=True)

    payload = f"DRIVER_{driver.id}"
    file_name = f"driver_{driver.id}.png"
    file_path = os.path.join(qr_folder, file_name)

    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(payload)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(file_path)

    driver.qr_filename = file_name


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/driver/register", methods=["GET", "POST"])
def driver_register():
    if request.method == "POST":
        form = request.form
        required_fields = [
            "name",
            "license_number",
            "address",
            "contact_number",
            "username",
            "password",
        ]

        if not all(form.get(field, "").strip() for field in required_fields):
            flash("All fields are required.", "danger")
            return redirect(url_for("main.driver_register"))

        username = form["username"].strip()
        license_number = form["license_number"].strip()

        if Driver.query.filter((Driver.username == username) | (Driver.license_number == license_number)).first():
            flash("Username or license number already exists.", "danger")
            return redirect(url_for("main.driver_register"))

        driver = Driver(
            name=form["name"].strip(),
            license_number=license_number,
            address=form["address"].strip(),
            contact_number=form["contact_number"].strip(),
            username=username,
            password_hash=generate_password_hash(form["password"]),
            status="Pending",
        )
        db.session.add(driver)
        db.session.commit()

        flash("Registration submitted. Wait for admin approval.", "success")
        return redirect(url_for("main.driver_login"))

    return render_template("driver_register.html")


@main_bp.route("/driver/login", methods=["GET", "POST"])
def driver_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        driver = Driver.query.filter_by(username=username).first()
        if not driver or not check_password_hash(driver.password_hash, password):
            flash("Invalid credentials.", "danger")
            return redirect(url_for("main.driver_login"))

        session.clear()
        session["user_id"] = driver.id
        session["role"] = "driver"
        flash("Welcome back, driver.", "success")
        return redirect(url_for("main.driver_dashboard"))

    return render_template("driver_login.html")


@main_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin = Admin.query.filter_by(username=username).first()
        if not admin or not check_password_hash(admin.password_hash, password):
            flash("Invalid admin credentials.", "danger")
            return redirect(url_for("main.admin_login"))

        session.clear()
        session["user_id"] = admin.id
        session["role"] = "admin"
        flash("Admin login successful.", "success")
        return redirect(url_for("main.admin_dashboard"))

    return render_template("admin_login.html")


@main_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))


@main_bp.route("/driver/dashboard", methods=["GET", "POST"])
@role_required("driver")
def driver_dashboard():
    driver = get_current_driver()
    if not driver:
        flash("Driver session invalid.", "danger")
        return redirect(url_for("main.driver_login"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        address = request.form.get("address", "").strip()
        contact_number = request.form.get("contact_number", "").strip()
        if not all([name, address, contact_number]):
            flash("Name, address, and contact number are required.", "danger")
            return redirect(url_for("main.driver_dashboard"))

        driver.name = name
        driver.address = address
        driver.contact_number = contact_number

        new_password = request.form.get("password", "").strip()
        if new_password:
            driver.password_hash = generate_password_hash(new_password)

        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("main.driver_dashboard"))

    return render_template("driver_dashboard.html", driver=driver)


@main_bp.route("/admin/dashboard")
@role_required("admin")
def admin_dashboard():
    status_filter = request.args.get("status", "All")
    search = request.args.get("search", "").strip()

    query = Driver.query
    if status_filter in ["Pending", "Active", "Rejected"]:
        query = query.filter_by(status=status_filter)

    if search:
        like_term = f"%{search}%"
        query = query.filter(
            (Driver.name.ilike(like_term))
            | (Driver.username.ilike(like_term))
            | (Driver.license_number.ilike(like_term))
        )

    drivers = query.order_by(Driver.created_at.desc()).all()

    counts = {
        "All": Driver.query.count(),
        "Pending": Driver.query.filter_by(status="Pending").count(),
        "Active": Driver.query.filter_by(status="Active").count(),
        "Rejected": Driver.query.filter_by(status="Rejected").count(),
    }

    return render_template(
        "admin_dashboard.html",
        drivers=drivers,
        status_filter=status_filter,
        search=search,
        counts=counts,
    )


@main_bp.route("/admin/driver/<int:driver_id>/status/<string:new_status>", methods=["POST"])
@role_required("admin")
def update_driver_status(driver_id, new_status):
    driver = Driver.query.get_or_404(driver_id)
    if new_status not in ["Pending", "Active", "Rejected"]:
        flash("Invalid status.", "danger")
        return redirect(url_for("main.admin_dashboard"))

    driver.status = new_status

    if new_status == "Active":
        generate_driver_qr(driver, main_bp.root_path)
    elif new_status in ["Pending", "Rejected"]:
        if driver.qr_filename:
            qr_path = os.path.join(main_bp.root_path, "static", "qr_codes", driver.qr_filename)
            if os.path.exists(qr_path):
                os.remove(qr_path)
            driver.qr_filename = None

    db.session.commit()
    flash(f"Driver status updated to {new_status}.", "success")
    return redirect(url_for("main.admin_dashboard"))


@main_bp.route("/admin/driver/<int:driver_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def edit_driver(driver_id):
    driver = Driver.query.get_or_404(driver_id)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        license_number = request.form.get("license_number", "").strip()
        address = request.form.get("address", "").strip()
        contact_number = request.form.get("contact_number", "").strip()
        username = request.form.get("username", "").strip()
        if not all([name, license_number, address, contact_number, username]):
            flash("All fields except password are required.", "danger")
            return redirect(url_for("main.edit_driver", driver_id=driver.id))

        duplicate_user = Driver.query.filter(Driver.username == username, Driver.id != driver.id).first()
        duplicate_license = Driver.query.filter(Driver.license_number == license_number, Driver.id != driver.id).first()
        if duplicate_user or duplicate_license:
            flash("Username or license number already exists.", "danger")
            return redirect(url_for("main.edit_driver", driver_id=driver.id))

        driver.name = name
        driver.license_number = license_number
        driver.address = address
        driver.contact_number = contact_number
        driver.username = username

        new_password = request.form.get("password", "").strip()
        if new_password:
            driver.password_hash = generate_password_hash(new_password)

        db.session.commit()
        flash("Driver details updated.", "success")
        return redirect(url_for("main.admin_dashboard"))

    return render_template("edit_driver.html", driver=driver)


@main_bp.route("/admin/driver/<int:driver_id>/delete", methods=["POST"])
@role_required("admin")
def delete_driver(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    if driver.qr_filename:
        qr_path = os.path.join(main_bp.root_path, "static", "qr_codes", driver.qr_filename)
        if os.path.exists(qr_path):
            os.remove(qr_path)

    db.session.delete(driver)
    db.session.commit()
    flash("Driver deleted.", "warning")
    return redirect(url_for("main.admin_dashboard"))


@main_bp.route("/scanner")
def scanner_page():
    return render_template("scanner.html")


@main_bp.route("/api/scan", methods=["POST"])
def scan_driver():
    payload = request.get_json(silent=True) or {}
    qr_value = str(payload.get("qr_data", "")).strip()

    if not qr_value.startswith("DRIVER_"):
        return jsonify({"ok": False, "message": "Invalid QR code format."}), 400

    try:
        driver_id = int(qr_value.split("_", 1)[1])
    except (IndexError, ValueError):
        return jsonify({"ok": False, "message": "Malformed QR code."}), 400

    driver = Driver.query.get(driver_id)
    if not driver:
        return jsonify({"ok": False, "message": "Driver not found."}), 404

    if driver.status != "Active":
        db.session.add(
            ScanHistory(
                driver_id=driver.id,
                scanner_ip=request.remote_addr,
                result="Rejected",
            )
        )
        db.session.commit()
        return (
            jsonify(
                {
                    "ok": False,
                    "message": "Driver is not authorized or not approved.",
                    "driver": {
                        "name": driver.name,
                        "license_number": driver.license_number,
                        "address": driver.address,
                        "contact_number": driver.contact_number,
                        "status": driver.status,
                    },
                }
            ),
            403,
        )

    db.session.add(
        ScanHistory(
            driver_id=driver.id,
            scanner_ip=request.remote_addr,
            result="Authorized",
        )
    )
    db.session.commit()

    return jsonify(
        {
            "ok": True,
            "message": "Driver is verified and authorized.",
            "driver": {
                "name": driver.name,
                "license_number": driver.license_number,
                "address": driver.address,
                "contact_number": driver.contact_number,
                "status": driver.status,
            },
        }
    )


@main_bp.route("/admin/scan-history")
@role_required("admin")
def scan_history():
    logs = ScanHistory.query.order_by(ScanHistory.scanned_at.desc()).limit(100).all()
    return render_template("scan_history.html", logs=logs)
