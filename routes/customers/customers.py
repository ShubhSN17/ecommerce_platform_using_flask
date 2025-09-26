from flask import Blueprint, render_template, request, redirect, url_for, session
import pandas as pd
import os

customers_bp = Blueprint("customers", __name__, template_folder="../../templates/customers")

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data.xlsx")

def ensure_customers_sheet():
    if not os.path.exists(DATA_PATH):
        df = pd.DataFrame(columns=["id","name","email","phone","address"])
        with pd.ExcelWriter(DATA_PATH) as writer:
            df.to_excel(writer, sheet_name="customers", index=False)
    else:
        try:
            pd.read_excel(DATA_PATH, sheet_name="customers")
        except Exception:
            df = pd.DataFrame(columns=["id","name","email","phone","address"])
            with pd.ExcelWriter(DATA_PATH, mode="a", if_sheet_exists="replace") as writer:
                df.to_excel(writer, sheet_name="customers", index=False)

def load_customers_df():
    ensure_customers_sheet()
    df = pd.read_excel(DATA_PATH, sheet_name="customers", dtype=str)
    df.columns = [c.lower() for c in df.columns]
    return df.fillna("")

def save_customers_df(df):
    with pd.ExcelWriter(DATA_PATH, mode="a", if_sheet_exists="replace") as writer:
        df.to_excel(writer, sheet_name="customers", index=False)

@customers_bp.route("/details")
def details():
    # If admin, show all users (including sellers and admins)
    if session.get('role') == 'admin':
        # reuse users loader to ensure sheet exists and consistent columns
        try:
            from routes.users.users import load_users_df
            users_df = load_users_df()
        except Exception:
            # fallback: empty users frame with expected columns
            users_df = pd.DataFrame(columns=["Id", "Username", "Password", "Email", "Phone", "Address", "Role"]).fillna("")
        print(f"ADMIN VIEW: Loaded {len(users_df)} users for details page.")
        rows = users_df.to_dict(orient="records")
        return render_template("customers/details.html", customers=rows, show_users=True)

    # non-admin: show customers sheet
    df = load_customers_df()
    rows = df.to_dict(orient="records")
    return render_template("customers/details.html", customers=rows, show_users=False)

@customers_bp.route("/add", methods=["GET","POST"])
def add_customer():
    if request.method == "POST":
        df = load_customers_df()
        new_id = 1
        if not df.empty:
            try:
                new_id = int(df["id"].astype(int).max()) + 1
            except:
                new_id = len(df) + 1
        rec = {
            "id": new_id,
            "name": request.form.get("name",""),
            "email": request.form.get("email",""),
            "phone": request.form.get("phone",""),
            "address": request.form.get("address","")
        }
        # pandas.DataFrame.append is deprecated; use concat
        df = pd.concat([df, pd.DataFrame([rec])], ignore_index=True)
        save_customers_df(df)
        return redirect(url_for("customers.details"))
    return render_template("customers/add.html")

@customers_bp.route("/edit/<int:id>", methods=["GET","POST"])
def edit_customer(id):
    df = load_customers_df()
    if request.method == "POST":
        idx = df[df["id"].astype(int) == id].index
        if not idx.empty:
            df.loc[idx[0], "name"] = request.form.get("name","")
            df.loc[idx[0], "email"] = request.form.get("email","")
            df.loc[idx[0], "phone"] = request.form.get("phone","")
            df.loc[idx[0], "address"] = request.form.get("address","")
            save_customers_df(df)
        return redirect(url_for("customers.details"))
    row = df[df["id"].astype(int) == id]
    if row.empty:
        return redirect(url_for("customers.details"))
    c = row.iloc[0].to_dict()
    return render_template("customers/edit.html", c=c)

@customers_bp.route("/delete/<int:id>", methods=["GET"])
def delete_customer(id):
    df = load_customers_df()
    df = df[df["id"].astype(int) != id]
    save_customers_df(df)
    return redirect(url_for("customers.details"))