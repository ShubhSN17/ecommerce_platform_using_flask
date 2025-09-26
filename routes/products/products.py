from flask import Blueprint, render_template, request, redirect, url_for, session, current_app
import pandas as pd
import os

products_bp = Blueprint("products", __name__, template_folder="../../templates/products")

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data.xlsx")

def ensure_products_sheet():
    if not os.path.exists(DATA_PATH):
        df = pd.DataFrame(columns=["id","name","price","stock","details","sellerid"])
        with pd.ExcelWriter(DATA_PATH) as writer:
            df.to_excel(writer, sheet_name="products", index=False)
    else:
        try:
            pd.read_excel(DATA_PATH, sheet_name="products")
        except Exception:
            df = pd.DataFrame(columns=["id","name","price","stock","details","sellerid"])
            with pd.ExcelWriter(DATA_PATH, mode="a", if_sheet_exists="replace") as writer:
                df.to_excel(writer, sheet_name="products", index=False)

def load_products_df():
    ensure_products_sheet()
    df = pd.read_excel(DATA_PATH, sheet_name="products", dtype=str)
    # normalize column names to lower
    df.columns = [c.lower() for c in df.columns]
    return df.fillna("")

def save_products_df(df):
    with pd.ExcelWriter(DATA_PATH, mode="a", if_sheet_exists="replace") as writer:
        df.to_excel(writer, sheet_name="products", index=False)

@products_bp.route("/shop")
def shop():
    df = load_products_df()
    products = df.to_dict(orient="records")
    # Shop list should not display seller info here; individual product view will show details
    return render_template("shop.html", products=products)

@products_bp.route("/details")
def product_details():
    # Seller view: show only own products
    df = load_products_df()
    user_id = session.get("user_id")
    role = session.get("role", "")
    if role == "Seller" and user_id:
        df = df[df["sellerid"].astype(str) == str(user_id)]
    # Load users for seller name lookup
    users_df = pd.read_excel(DATA_PATH, sheet_name="users", dtype=str).fillna("")
    user_map = {str(row["Id"]): row["Username"] for _, row in users_df.iterrows()}
    products = df.to_dict(orient="records")
    for p in products:
        p["seller_name"] = user_map.get(str(p.get("sellerid")), "Unknown")
    return render_template("details.html", products=products)

@products_bp.route("/add", methods=["GET","POST"])
def add_product():
    if request.method == "POST":
        df = load_products_df()
        new_id = 1
        if not df.empty:
            try:
                new_id = int(df["id"].astype(int).max()) + 1
            except Exception:
                new_id = len(df) + 1
        sellerid = session.get("user_id", "")
        rec = {
            "id": new_id,
            "name": request.form.get("name",""),
            "price": request.form.get("price","0"),
            "stock": request.form.get("stock","0"),
            "details": request.form.get("details",""),
            "sellerid": sellerid
        }
        df = pd.concat([df, pd.DataFrame([rec])], ignore_index=True)
        save_products_df(df)
        return redirect(url_for("products.product_details"))
    return render_template("add.html")

@products_bp.route("/edit/<int:id>", methods=["GET","POST"])
def edit_product(id):
    df = load_products_df()
    if request.method == "POST":
        idx = df[df["id"].astype(int) == id].index
        if not idx.empty:
            df.loc[idx[0], "name"] = request.form.get("name","")
            df.loc[idx[0], "price"] = request.form.get("price","0")
            df.loc[idx[0], "stock"] = request.form.get("stock","0")
            df.loc[idx[0], "details"] = request.form.get("details","")
            save_products_df(df)
        return redirect(url_for("products.product_details"))
    row = df[df["id"].astype(int) == id]
    if row.empty:
        return redirect(url_for("products.product_details"))
    product = row.iloc[0].to_dict()
    return render_template("edit.html", p=product)


@products_bp.route("/delete/<int:id>", methods=["GET"]) 
def delete_product(id):
    df = load_products_df()
    # only allow deletion if admin or owner
    role = session.get("role", "")
    user_id = session.get("user_id")
    row = df[df["id"].astype(int) == id]
    if row.empty:
        return redirect(url_for("products.product_details"))
    sellerid = str(row.iloc[0].get("sellerid", ""))
    if role == "admin" or (user_id and str(user_id) == sellerid):
        df = df[df["id"].astype(int) != id]
        save_products_df(df)
    return redirect(url_for("products.product_details"))

@products_bp.route("/buy/<int:id>", methods=["GET","POST"])
def buy(id):
    df = load_products_df()
    row = df[df["id"].astype(int) == id]
    if row.empty:
        return redirect(url_for("products.shop"))
    product = row.iloc[0].to_dict()
    if request.method == "POST":
        qty = int(request.form.get("quantity", "1"))
        # update stock
        curr_stock = int(product.get("stock") or 0)
        if qty > curr_stock:
            return render_template("buy.html", product=product, error="Not enough stock")
        df.loc[row.index[0], "stock"] = str(curr_stock - qty)
        save_products_df(df)
        # create simple order row
        import pandas as pd, os
        DATA_PATH2 = DATA_PATH
        try:
            orders = pd.read_excel(DATA_PATH2, sheet_name="orders", dtype=str)
        except Exception:
            orders = pd.DataFrame(columns=["id","productid","userid","quantity","total"])
        new_id = 1
        if not orders.empty:
            try:
                new_id = int(orders["id"].astype(int).max()) + 1
            except:
                new_id = len(orders) + 1
        userid = session.get("user_id","")
        total = float(product.get("price") or 0) * qty
        orders = pd.concat([
            orders,
            pd.DataFrame([{
                "id": new_id,
                "productid": id,
                "userid": userid,
                "quantity": qty,
                "total": total
            }])
        ], ignore_index=True)
        with pd.ExcelWriter(DATA_PATH2, mode="a", if_sheet_exists="replace") as writer:
            orders.to_excel(writer, sheet_name="orders", index=False)
        return redirect(url_for("orders.my_orders"))
    return render_template("buy.html", product=product)


@products_bp.route('/view/<int:id>')
def view_product(id):
    df = load_products_df()
    row = df[df["id"].astype(int) == id]
    if row.empty:
        return redirect(url_for("products.shop"))
    product = row.iloc[0].to_dict()
    # don't include seller info in this view per request
    return render_template('view.html', product=product)