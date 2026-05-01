import os
from pathlib import Path

from flask import Flask, render_template
from werkzeug.exceptions import HTTPException, InternalServerError
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash

from .models import Admin, db
from .routes import main_bp


# Project base directory (root of repository)
BASE_DIR = Path(__file__).resolve().parent.parent


def create_app():
	instance_dir = BASE_DIR / "instance"
	instance_dir.mkdir(parents=True, exist_ok=True)

	app = Flask(
		__name__,
		template_folder=str(Path(__file__).parent / "templates"),
		static_folder=str(Path(__file__).parent / "static"),
		instance_path=str(instance_dir),
	)
	app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

	app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-in-production")
	default_db_path = instance_dir / "qride_driver_system.db"
	app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
		"DATABASE_URL", f"sqlite:///{default_db_path.as_posix()}"
	)
	app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

	@app.after_request
	def add_security_headers(response):
		response.headers[
			"Content-Security-Policy"
		] = (
			"default-src 'self'; "
			"script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com; "
			"style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
			"img-src 'self' data: blob:; "
			"media-src 'self' blob:; "
			"connect-src 'self' https: wss:; "
			"frame-src 'self'; "
			"font-src 'self' https://cdn.jsdelivr.net;"
		)
		response.headers["X-Frame-Options"] = "SAMEORIGIN"
		response.headers["X-XSS-Protection"] = "1; mode=block"
		response.headers["X-Content-Type-Options"] = "nosniff"
		response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
		return response

	db.init_app(app)
	app.register_blueprint(main_bp)

	with app.app_context():
		db.create_all()
		seed_admin()

	@app.errorhandler(404)
	def not_found(_error):
		return render_template("404.html"), 404

	@app.errorhandler(Exception)
	def server_error(error):
		if isinstance(error, HTTPException) and not isinstance(error, InternalServerError):
			return error
		root_error = getattr(error, "original_exception", None) or error
		app.logger.exception("Unhandled application error: %s", root_error)
		try:
			db.session.rollback()
		except Exception:
			pass
		return render_template("500.html"), 500

	return app


def seed_admin():
	default_username = "admin"
	default_password = "admin123"

	if not Admin.query.filter_by(username=default_username).first():
		admin = Admin(
			username=default_username,
			password_hash=generate_password_hash(default_password),
		)
		db.session.add(admin)
		db.session.commit()


# Expose the application for WSGI servers (e.g., PythonAnywhere)
app = create_app()

