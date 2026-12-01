from flask import Flask, render_template
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from config import Config
from models import Producto, Usuario, db
from routes.admin_routes import admin_bp
from routes.ai_routes import ai_bp
from routes.auth_routes import auth_bp
from routes.cart_routes import cart_bp
from routes.cliente_routes import cliente_bp
from routes.order_routes import order_bp
from routes.product_routes import product_bp

login_manager=LoginManager()
csrf=CSRFProtect()

@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(Usuario,int(user_id))
    except (TypeError,ValueError):
        return None

def create_app(test_config=None):
    app=Flask(__name__)
    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    @app.template_filter("clp")
    def formato_clp(valor):
        if valor is None:
            return "0"
        try:
            return f"{int(valor):,}".replace(",",".")
        except (TypeError,ValueError):
            return "0"

    db.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view="auth.login"
    login_manager.login_message="Debes iniciar sesión para continuar."
    login_manager.login_message_category="warning"

    csrf.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(cliente_bp)
    app.register_blueprint(ai_bp)

    csrf.exempt(app.view_functions["cart.webpay_retorno"])

    @app.route("/")
    def index():
        productos=(
            Producto.query
            .filter_by(activo=True)
            .order_by(Producto.destacado.desc())
            .all()
        )
        return render_template(
            "index.html",
            productos=productos
        )

    with app.app_context():
        db.create_all()

    return app

if __name__=="__main__":
    app=create_app()
    app.run(debug=True)