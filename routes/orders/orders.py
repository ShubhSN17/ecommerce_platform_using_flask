from flask import Blueprint, render_template, session
import pandas as pd
import os

orders_bp = Blueprint("orders", __name__, template_folder="../../templates/orders")

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data.xlsx")

def load_orders_df():
    try:
        df = pd.read_excel(DATA_PATH, sheet_name="orders", dtype=str)
        df.columns = [c.lower() for c in df.columns]
        return df.fillna("")
    except Exception:
        return pd.DataFrame(columns=["id","productid","userid","quantity","total"])

@orders_bp.route("/myorders")
def my_orders():
    df = load_orders_df()
    uid = session.get("user_id")
    if uid:
        df_user = df[df["userid"].astype(str) == str(uid)]
    else:
        df_user = pd.DataFrame(columns=df.columns)
    return render_template("myorders.html", orders=df_user.to_dict(orient="records"))