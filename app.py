from flask import Flask
import os

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    secret = os.environ.get("SECRET_KEY", "dev_secret")
    if secret == "dev_secret":
        print("WARNING: Using default secret key. Set SECRET_KEY in your .env file for production.")
    app.secret_key = secret

    from routes.users.users import users_bp
    from routes.products.products import products_bp
    from routes.customers.customers import customers_bp
    from routes.orders.orders import orders_bp

    app.register_blueprint(users_bp, url_prefix="/users")
    app.register_blueprint(products_bp, url_prefix="/products")
    app.register_blueprint(customers_bp, url_prefix="/customers")
    app.register_blueprint(orders_bp, url_prefix="/orders")

    @app.route("/")
    def index():
        return "<script>window.location='/users/login'</script>"

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)