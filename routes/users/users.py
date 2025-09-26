from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
import pandas as pd
import os

users_bp = Blueprint("users", __name__, template_folder="../../templates/users")

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data.xlsx")

def ensure_users_sheet():
    import openpyxl
    if not os.path.exists(DATA_PATH):
        # create default workbook with 'users' sheet
        df = pd.DataFrame(columns=["Id","Username","Password","Email","Phone","Address","Role"])
        with pd.ExcelWriter(DATA_PATH) as writer:
            df.to_excel(writer, sheet_name="users", index=False)
    else:
        # ensure 'users' sheet exists
        try:
            sheets = pd.ExcelFile(DATA_PATH).sheet_names
            if "users" not in sheets:
                # add 'users' sheet to existing workbook
                book = openpyxl.load_workbook(DATA_PATH)
                with pd.ExcelWriter(DATA_PATH, engine="openpyxl", mode="a", if_sheet_exists="overlay") as writer:
                    writer.book = book
                    df = pd.DataFrame(columns=["Id","Username","Password","Email","Phone","Address","Role"])
                    df.to_excel(writer, sheet_name="users", index=False)
        except Exception:
            # fallback: recreate file with 'users' sheet only
            df = pd.DataFrame(columns=["Id","Username","Password","Email","Phone","Address","Role"])
            with pd.ExcelWriter(DATA_PATH) as writer:
                df.to_excel(writer, sheet_name="users", index=False)

def load_users_df():
    ensure_users_sheet()
    df = pd.read_excel(DATA_PATH, sheet_name="users", dtype=str)
    return df.fillna("")

def save_users_df(df):
    with pd.ExcelWriter(DATA_PATH, mode="a", if_sheet_exists="replace") as writer:
        df.to_excel(writer, sheet_name="users", index=False)

@users_bp.route("/login", methods=["GET","POST"])
def login_user():
    # Only show flashes on login page (templates/login will render them)
    try:
        if request.method == "POST":
            username = request.form.get("username","").strip()
            password = request.form.get("password","").strip()
            print(f"Login attempt: username={username}, password={password}")
            df = load_users_df()
            print(f"Loaded users: {df.shape[0]} rows, columns: {df.columns.tolist()}")
            match = df[df["Username"].str.lower() == username.lower()]
            print(f"Matched users: {match.shape[0]}")
            if not match.empty and match.iloc[0]["Password"] == password:
                user = match.iloc[0]
                session["user_id"] = int(user["Id"])
                session["username"] = user["Username"]
                session["role"] = user["Role"]
                print(f"Login success for user_id={user['Id']}")
                return redirect(url_for("products.shop"))
            else:
                print("Login failed: invalid credentials")
                flash("Invalid credentials", "danger")
                return redirect(url_for("users.login_user"))
        print("Rendering login.html")
        return render_template("login.html")
    except Exception as e:
        print(f"Error in login_user: {e}")
        return "Login error: " + str(e)

@users_bp.route("/register", methods=["GET","POST"])
def register_user():
    try:
        if request.method == "POST":
            df = load_users_df()
            print(f"Loaded users for registration: {df.shape[0]} rows, columns: {df.columns.tolist()}")
            username = request.form.get("username","").strip()
            print(f"Register attempt: username={username}")
            if username == "":
                print("Registration failed: Username required")
                return render_template("register.html", error="Username required")
            new_id = 1
            if not df.empty:
                new_id = int(df["Id"].max()) + 1
            new_user = {
                "Id": new_id,
                "Username": username,
                "Password": request.form.get("password","").strip(),
                "Email": request.form.get("email","").strip(),
                "Phone": request.form.get("phone","").strip(),
                "Address": request.form.get("address","").strip(),
                "Role": request.form.get("role","User")
            }
            print(f"New user dict: {new_user}")
            df = pd.concat([df, pd.DataFrame([new_user])], ignore_index=True)
            save_users_df(df)
            print("User saved successfully")
            flash("Registration successful. Please login.", "success")
            return redirect(url_for("users.login_user"))
        print("Rendering register.html")
        return render_template("register.html")
    except Exception as e:
        print(f"Error in register_user: {e}")
        return "Register error: " + str(e)

@users_bp.route("/logout")
def logout_user():
    session.clear()
    return redirect(url_for("users.login_user"))