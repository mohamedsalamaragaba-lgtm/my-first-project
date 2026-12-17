
from flask import (
    Flask, request, jsonify, session,
    redirect, url_for, render_template_string,
    send_from_directory
)
from functools import wraps
from datetime import timedelta
from database import initialize_database, verify_client, create_client
import os
import hmac
import secrets

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# مفتاح الجلسات
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# بيانات دخول المسؤول - تُضبط من متغيرات البيئة
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

# إعدادات الحماية
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("HTTPS_ONLY") == "1"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

# إنشاء قاعدة البيانات
initialize_database()


# التحقق من تسجيل دخول العميل
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("client_logged_in"):
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


# التحقق من تسجيل دخول المسؤول
def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return function(*args, **kwargs)
    return wrapper


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# صفحة دخول العميل
LOGIN_PAGE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>دخول العميل</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0; min-height: 100vh; display: flex;
    align-items: center; justify-content: center;
    background: #071629; color: white;
    font-family: Arial, sans-serif;
}
.login-box {
    width: 90%; max-width: 400px; padding: 35px;
    background: #102b48; border: 1px solid #24618a;
    border-radius: 20px; text-align: center;
    box-shadow: 0 10px 40px #0008;
}
h2 { color: #45d6e8; }
input {
    width: 100%; padding: 14px; margin: 10px 0;
    border-radius: 10px; border: 1px solid #24618a;
    background: #071a2d; color: white; font-size: 16px;
}
button {
    width: 100%; padding: 14px; margin-top: 12px;
    border: 0; border-radius: 10px;
    background: #18b8c8; color: white;
    font-size: 17px; cursor: pointer;
}
.error { color: #ffaaaa; }
</style>
</head>
<body>
<div class="login-box">
    <h2>AI Medical Lab Scanner</h2>
    <p>سجّل دخولك للمتابعة</p>

    {% if error %}
        <p class="error">{{ error }}</p>
    {% endif %}

    <form method="POST">
        <input type="text" name="username"
               placeholder="اسم المستخدم" required
               autocomplete="username">

        <input type="password" name="password"
               placeholder="كلمة المرور" required
               autocomplete="current-password">

        <button type="submit">تسجيل الدخول</button>
    </form>
</div>
</body>
</html>
"""


# صفحة دخول المسؤول
ADMIN_LOGIN_PAGE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>دخول المسؤول</title>
<style>
body {
    margin: 0; min-height: 100vh; display: flex;
    align-items: center; justify-content: center;
    background: #071629; color: white;
    font-family: Arial, sans-serif;
}
.box {
    width: 90%; max-width: 400px; padding: 30px;
    background: #102b48; border-radius: 18px;
    text-align: center;
}
input, button {
    width: 100%; padding: 14px; margin: 10px 0;
    border-radius: 9px; box-sizing: border-box;
}
input { background: #071a2d; color: white; border: 1px solid #24618a; }
button { background: #18b8c8; color: white; border: 0; cursor: pointer; }
.error { color: #ffaaaa; }
</style>
</head>
<body>
<div class="box">
    <h2>لوحة المسؤول</h2>
    {% if error %}<p class="error">{{ error }}</p>{% endif %}
    <form method="POST">
        <input name="username" placeholder="اسم المسؤول" required>
        <input name="password" type="password"
               placeholder="كلمة المرور" required>
        <button type="submit">دخول</button>
    </form>
</div>
</body>
</html>
"""


# لوحة إدارة العملاء
ADMIN_PAGE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>إدارة العملاء</title>
<style>
body {
    margin: 0; padding: 30px;
    background: #071629; color: white;
    font-family: Arial, sans-serif;
}
.box {
    max-width: 500px; margin: 30px auto;
    padding: 25px; background: #102b48;
    border-radius: 18px;
}
input, button {
    width: 100%; padding: 14px; margin: 10px 0;
    box-sizing: border-box; border-radius: 9px;
}
input { background: #071a2d; color: white; border: 1px solid #24618a; }
button { background: #18b8c8; color: white; border: 0; cursor: pointer; }
.message { color: #8df5ff; }
</style>
</head>
<body>
<div class="box">
    <h2>لوحة إدارة العملاء</h2>
    {% if message %}<p class="message">{{ message }}</p>{% endif %}

    <h3>إضافة عميل جديد</h3>
    <form method="POST">
        <input name="new_username" placeholder="اسم العميل" required>
        <input name="new_password" type="password"
               placeholder="كلمة مرور العميل" required>
        <button type="submit">إنشاء حساب العميل</button>
    </form>

    <form action="/admin/logout" method="POST">
        <button type="submit">تسجيل خروج المسؤول</button>
    </form>
</div>
</body>
</html>
"""


# تسجيل دخول العميل
@app.route("/login", methods=["GET", "POST"])
def login():

    if session.get("client_logged_in"):
        return redirect(url_for("home"))

    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if verify_client(username, password):
            session.clear()
            session["client_logged_in"] = True
            session["client_username"] = username
            session.permanent = True
            return redirect(url_for("home"))

        error = "اسم المستخدم أو كلمة المرور غير صحيحة"

    return render_template_string(LOGIN_PAGE, error=error)


# دخول المسؤول
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if session.get("admin_logged_in"):
        return redirect(url_for("admin_panel"))

    error = None

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if (
            ADMIN_USERNAME
            and ADMIN_PASSWORD
            and hmac.compare_digest(username, ADMIN_USERNAME)
            and hmac.compare_digest(password, ADMIN_PASSWORD)
        ):
            session.clear()
            session["admin_logged_in"] = True
            session.permanent = True
            return redirect(url_for("admin_panel"))

        error = "بيانات المسؤول غير صحيحة"

    return render_template_string(ADMIN_LOGIN_PAGE, error=error)


# لوحة المسؤول وإنشاء حسابات العملاء
@app.route("/admin", methods=["GET", "POST"])
@admin_required
def admin_panel():

    message = None

    if request.method == "POST":
        username = request.form.get("new_username", "").strip()
        password = request.form.get("new_password", "")

        if len(username) < 3:
            message = "اسم المستخدم يجب أن يكون 3 أحرف على الأقل"

        elif len(password) < 12:
            message = "كلمة المرور يجب أن تكون 12 حرفًا على الأقل"

        elif create_client(username, password):
            message = "تم إنشاء حساب العميل بنجاح"

        else:
            message = "اسم المستخدم مستخدم بالفعل"

    return render_template_string(ADMIN_PAGE, message=message)


# تسجيل خروج المسؤول
@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


# الصفحة الرئيسية للعميل
@app.route("/")
@login_required
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/style.css")
@login_required
def stylesheet():
    return send_from_directory(BASE_DIR, "style.css")


@app.route("/script.js")
@login_required
def javascript():
    return send_from_directory(BASE_DIR, "script.js")


# تسجيل خروج العميل
@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


# استقبال الصور دون تخزينها
@app.route("/upload", methods=["POST"])
@login_required
def upload_report():

    if "report" not in request.files:
        return jsonify({"error": "لم يتم إرسال صورة"}), 400

    file = request.files["report"]

    if file.filename == "":
        return jsonify({"error": "لم يتم اختيار ملف"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "نوع الملف غير مدعوم"}), 400

    image_data = file.read()

    if not image_data:
        return jsonify({"error": "الصورة فارغة"}), 400

    return jsonify({
        "status": "success",
        "message": "تم استقبال الصورة دون تخزينها"
    })


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "error": "حجم الصورة أكبر من 5 ميجابايت"
    }), 413


# التشغيل المحلي للتجربة
if __name__ == "__main__":
    print("الموقع يعمل محلياً.")
    print("صفحة العميل: http://127.0.0.1:5000")
    print("صفحة المسؤول: http://127.0.0.1:5000/admin/login")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
