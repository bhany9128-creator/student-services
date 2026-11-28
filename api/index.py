import os
import time
from flask import Flask, render_template_string, request, redirect, url_for, send_from_directory
from werkzeug.utils import secure_filename

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

def is_image(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in IMAGE_EXTENSIONS

users_points = {}

current_user = {
    "name": "",
    "faculty": "",
}

services = []
orders = []
PENALTY_POINTS = 15
message = ""


def get_points(username):
    if not username:
        return 0
    if username not in users_points:
        users_points[username] = 100
    return users_points[username]


HTML_TEMPLATE = """
<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>منصة تبادل الخدمات الطلابية</title>
    <style>
        body { font-family: Tahoma, Arial, sans-serif; background: #f1f5f9; margin: 0; padding: 14px; color: #1e293b; }
        .container { max-width: 820px; margin: auto; }
        .header { background: #1e3a8a; color: white; padding: 18px; border-radius: 12px; }
        .wallet { background: #dbeafe; color: #1e40af; padding: 10px 14px; border-radius: 8px; margin-top: 10px; font-weight: bold; }
        .alert { background: #fef3c7; color: #92400e; padding: 12px; border-radius: 8px; margin: 14px 0; font-weight: bold; text-align: center; }
        .box { background: white; padding: 16px; margin: 14px 0; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.07); }
        .card { border: 1px solid #e2e8f0; padding: 14px; margin: 12px 0; border-radius: 8px; background: #f8fafc; }
        .badge { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 12px; font-weight: bold; }
        .b-pending { background: #e0f2fe; color: #0369a1; }
        .b-done { background: #dcfce7; color: #15803d; }
        .b-complaint { background: #fee2e2; color: #b91c1c; }
        .b-refund { background: #fef9c3; color: #a16207; }
        input { width: 100%; padding: 9px; margin: 5px 0; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; }
        .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
        .btn { border: none; padding: 8px 12px; border-radius: 6px; cursor: pointer; text-decoration: none; font-size: 13px; display: inline-block; color: white; margin-top: 6px; }
        .btn-green { background: #16a34a; }
        .btn-blue { background: #2563eb; }
        .btn-red { background: #dc2626; }
        .btn-dark { background: #334155; }
        .chat-box { background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px; margin-top: 10px; }
        .msg { padding: 8px 10px; margin: 6px 0; border-radius: 6px; background: #f1f5f9; font-size: 13px; }
        .chat-img { max-width: 220px; max-height: 220px; border-radius: 8px; margin-top: 6px; display: block; border: 1px solid #cbd5e1; }
        .file-link { display: inline-block; margin-top: 6px; background: #e0e7ff; color: #1e40af; padding: 5px 10px; border-radius: 6px; text-decoration: none; font-weight: bold; }
    </style>
</head>
<body>
<div class="container">

    <div class="header">
        <h2>منصة تبادل الخدمات الطلابية 🎓</h2>
        <div class="wallet">
            الاسم: {{ user.name if user.name else "لم يُسجَّل بعد" }} |
            الكلية: {{ user.faculty if user.faculty else "لم تُحدَّد بعد" }} |
            الرصيد: {{ user_points }} نقطة
        </div>

        <form method="POST" action="/register_user" style="margin-top: 12px;">
            <div class="grid-2">
                <input type="text" name="name" placeholder="اكتب اسمك" required>
                <input type="text" name="faculty" placeholder="اكتب كليتك" required>
            </div>
            <button type="submit" class="btn btn-dark">تسجيل بياناتي</button>
        </form>
    </div>

    {% if msg %}
    <div class="alert">{{ msg }}</div>
    {% endif %}

    <div class="box" style="border-right: 5px solid #dc2626;">
        <h3>🚨 إشعارات الشكاوى وتأكيد التسليم (لوحة الأدمن)</h3>
        {% set complaints = [] %}
        {% for o in orders if o.status == "complaint" %}
            {% set _ = complaints.append(o) %}
        {% endfor %}

        {% if complaints %}
            {% for o in complaints %}
            <div class="card">
                <strong>طلب رقم #{{ o.id }}: {{ o.title }}</strong><br>
                <span>الطالب: <strong>{{ o.buyer_name }}</strong> ({{ o.buyer_faculty }})</span> |
                <span>مقدم الخدمة: <strong>{{ o.provider_name }}</strong> ({{ o.provider_faculty }})</span><br>
                <span>النقاط المحجوزة: <strong>{{ o.points }} نقطة</strong> | الغرامة المقررة: <strong>{{ penalty }} نقطة</strong></span>

                <div class="chat-box">
                    <strong>سجل المحادثة والملفات المرفقة للفحص:</strong>
                    {% for m in o.messages %}
                        <div class="msg">
                            <strong>{{ m.sender }}:</strong> {{ m.text }}
                            {% if m.file_url %}
                                {% if m.is_image %}
                                    <a href="{{ m.file_url }}" target="_blank"><img src="{{ m.file_url }}" class="chat-img"></a>
                                {% else %}
                                    <br><a href="{{ m.file_url }}" target="_blank" class="file-link">📎 فتح/تحميل الملف: {{ m.file_name }}</a>
                                {% endif %}
                            {% endif %}
                        </div>
                    {% else %}
                        <div style="color: #64748b; font-size: 12px;">لا توجد رسائل أو ملفات مرسلة في الشات.</div>
                    {% endfor %}
                </div>

                <a href="/admin/resolve/{{ o.id }}/refund" class="btn btn-red">تأكيد عدم التسليم: استرجاع النقاط + خصم غرامة ({{ penalty }})</a>
                <a href="/admin/resolve/{{ o.id }}/complete" class="btn btn-green">رفض الشكوى وتحويل النقاط لمقدم الخدمة</a>
            </div>
            {% endfor %}
        {% else %}
            <p style="color: #64748b;">لا توجد شكاوى مفتوحة حالياً.</p>
        {% endif %}
    </div>

    <div class="box">
        <h3>الخدمات المتاحة:</h3>
        {% if services %}
            {% for s in services %}
            <div class="card">
                <strong style="font-size: 16px;">{{ s.title }}</strong><br>
                <small>مقدم الخدمة: <strong>{{ s.provider_name }}</strong> — كلية: <strong>{{ s.provider_faculty }}</strong></small><br>
                <span style="color: #2563eb; font-weight: bold;">السعر: {{ s.points }} نقطة</span>

                <form method="POST" action="/book/{{ s.id }}" style="margin-top: 8px;">
                    <div class="grid-2">
                        <input type="text" name="buyer_name" placeholder="اسم الطالب" required>
                        <input type="text" name="buyer_faculty" placeholder="كلية الطالب" required>
                    </div>
                    <button type="submit" class="btn btn-green">طلب الخدمة (حجز {{ s.points }} نقطة)</button>
                </form>
            </div>
            {% endfor %}
        {% else %}
            <p style="color: #64748b;">لا توجد خدمات مضافة حالياً.</p>
        {% endif %}
    </div>

    <div class="box">
        <h3>إضافة خدمة جديدة ➕</h3>
        <form method="POST" action="/add_service">
            <input type="text" name="title" placeholder="اسم الخدمة" required>
            <input type="number" name="points" placeholder="سعر الخدمة بالنقاط (مثلاً: 35)" min="10" required>
            <div class="grid-2">
                <input type="text" name="provider_name" placeholder="اسم صاحب الخدمة" required>
                <input type="text" name="provider_faculty" placeholder="كلية صاحب الخدمة" required>
            </div>
            <button type="submit" class="btn btn-blue" style="width: 100%;">نشر الخدمة</button>
        </form>
    </div>

    <div class="box">
        <h3>الطلبات والشات الداخلي (نص + صور + ملفات) 💬📎</h3>
        {% if orders %}
            {% for o in orders %}
            <div class="card">
                <strong>#{{ o.id }} — {{ o.title }}</strong> ({{ o.points }} نقطة)<br>
                <small>الطالب: {{ o.buyer_name }} ({{ o.buyer_faculty }}) | مقدم الخدمة: {{ o.provider_name }} ({{ o.provider_faculty }})</small><br>

                {% if o.status == "pending" %}
                    <span class="badge b-pending">قيد التنفيذ (النقاط محجوزة)</span><br>
                    <a href="/confirm_delivery/{{ o.id }}" class="btn btn-green">تم استلام الخدمة بنجاح</a>
                    <a href="/complain/{{ o.id }}" class="btn btn-red">الخدمة لم تُقدم (تقديم شكوى)</a>
                {% elif o.status == "completed" %}
                    <span class="badge b-done">مكتمل وتم تحويل النقاط</span>
                {% elif o.status == "complaint" %}
                    <span class="badge b-complaint">قيد الفحص (تم إرسال إشعار للأدمن)</span>
                {% elif o.status == "refunded" %}
                    <span class="badge b-refund">تم استرجاع النقاط للطالب وخصم غرامة من مقدم الخدمة</span>
                {% endif %}

                <div class="chat-box">
                    <strong>شات التواصل وتسليم الملفات:</strong>
                    {% for m in o.messages %}
                        <div class="msg">
                            <strong>{{ m.sender }}:</strong> {{ m.text }}
                            {% if m.file_url %}
                                {% if m.is_image %}
                                    <a href="{{ m.file_url }}" target="_blank"><img src="{{ m.file_url }}" class="chat-img"></a>
                                {% else %}
                                    <br><a href="{{ m.file_url }}" target="_blank" class="file-link">📎 {{ m.file_name }}</a>
                                {% endif %}
                            {% endif %}
                        </div>
                    {% else %}
                        <div style="color: #64748b; font-size: 12px;">ارسلوا التفاصيل أو ارفعوا الصور والملفات هنا.</div>
                    {% endfor %}

                    <form method="POST" action="/chat/{{ o.id }}" enctype="multipart/form-data" style="margin-top: 8px;">
                        <div class="grid-2">
                            <input type="text" name="sender" placeholder="اسم المرسل" required>
                            <input type="file" name="attachment" accept="*/*">
                        </div>
                        <input type="text" name="text" placeholder="اكتب رسالتك هنا (أو أرفق ملف/صورة فقط)...">
                        <button type="submit" class="btn btn-blue">إرسال في الشات</button>
                    </form>
                </div>
            </div>
            {% endfor %}
        {% else %}
            <p style="color: #64748b;">لا توجد طلبات حتى الآن.</p>
        {% endif %}
    </div>

</div>
</body>
</html>
"""


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/")
def home():
    pts = get_points(current_user["name"])
    return render_template_string(
        HTML_TEMPLATE,
        user=current_user,
        user_points=pts,
        services=services,
        orders=orders,
        penalty=PENALTY_POINTS,
        msg=message,
    )


@app.route("/register_user", methods=["POST"])
def register_user():
    global message
    name = request.form["name"].strip()
    faculty = request.form["faculty"].strip()
    if name and faculty:
        current_user["name"] = name
        current_user["faculty"] = faculty
        get_points(name)
        message = f"تم تسجيل بياناتك: {name} - كلية {faculty}."
    return redirect(url_for("home"))


@app.route("/add_service", methods=["POST"])
def add_service():
    global message
    provider_name = request.form["provider_name"].strip()
    provider_faculty = request.form["provider_faculty"].strip()
    get_points(provider_name)

    services.append({
        "id": len(services) + 1,
        "title": request.form["title"].strip(),
        "provider_name": provider_name,
        "provider_faculty": provider_faculty,
        "points": int(request.form["points"]),
    })
    message = f"تمت إضافة الخدمة باسم {provider_name} (كلية {provider_faculty})."
    return redirect(url_for("home"))


@app.route("/book/<int:service_id>", methods=["POST"])
def book_service(service_id):
    global message
    buyer_name = request.form["buyer_name"].strip()
    buyer_faculty = request.form["buyer_faculty"].strip()
    buyer_pts = get_points(buyer_name)

    for s in services:
        if s["id"] == service_id:
            get_points(s["provider_name"])
            if buyer_pts >= s["points"]:
                users_points[buyer_name] -= s["points"]
                orders.append({
                    "id": len(orders) + 1,
                    "title": s["title"],
                    "points": s["points"],
                    "buyer_name": buyer_name,
                    "buyer_faculty": buyer_faculty,
                    "provider_name": s["provider_name"],
                    "provider_faculty": s["provider_faculty"],
                    "status": "pending",
                    "messages": [],
                })
                message = f"تم حجز {s['points']} نقطة لطلب ({s['title']})."
            else:
                message = f"رصيد {buyer_name} ({buyer_pts} نقطة) لا يكفي لطلب الخدمة ({s['points']} نقطة)."
            break
    return redirect(url_for("home"))


@app.route("/chat/<int:order_id>", methods=["POST"])
def send_chat(order_id):
    sender = request.form["sender"].strip()
    text = request.form.get("text", "").strip()
    uploaded = request.files.get("attachment")

    file_url = None
    file_name = None
    img_flag = False

    if uploaded and uploaded.filename:
        original_name = uploaded.filename
        safe_name = f"{int(time.time())}_{secure_filename(original_name) or 'file'}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)
        uploaded.save(save_path)
        file_url = url_for("uploaded_file", filename=safe_name)
        file_name = original_name
        img_flag = is_image(original_name)

    if text or file_url:
        for o in orders:
            if o["id"] == order_id:
                o["messages"].append({
                    "sender": sender,
                    "text": text,
                    "file_url": file_url,
                    "file_name": file_name,
                    "is_image": img_flag,
                })
                break
    return redirect(url_for("home"))


@app.route("/confirm_delivery/<int:order_id>")
def confirm_delivery(order_id):
    global message
    for o in orders:
        if o["id"] == order_id and o["status"] == "pending":
            o["status"] = "completed"
            users_points[o["provider_name"]] = get_points(o["provider_name"]) + o["points"]
            message = f"تم تأكيد استلام الطلب #{order_id} وتحويل {o['points']} نقطة إلى {o['provider_name']}."
            break
    return redirect(url_for("home"))


@app.route("/complain/<int:order_id>")
def complain(order_id):
    global message
    for o in orders:
        if o["id"] == order_id and o["status"] == "pending":
            o["status"] = "complaint"
            message = f"تم تسجيل شكوى على الطلب #{order_id} وإرسال إشعار للأدمن للفحص."
            break
    return redirect(url_for("home"))


@app.route("/admin/resolve/<int:order_id>/<action>")
def admin_resolve(order_id, action):
    global message
    for o in orders:
        if o["id"] == order_id and o["status"] == "complaint":
            buyer = o["buyer_name"]
            provider = o["provider_name"]
            pts = o["points"]
            get_points(buyer)
            get_points(provider)

            if action == "refund":
                users_points[buyer] += pts
                users_points[provider] = max(0, users_points[provider] - PENALTY_POINTS)
                o["status"] = "refunded"
                message = f"تم استرجاع {pts} نقطة لـ {buyer} وخصم غرامة {PENALTY_POINTS} نقطة من {provider}."
            elif action == "complete":
                users_points[provider] += pts
                o["status"] = "completed"
                message = f"تم إغلاق الشكوى وتحويل {pts} نقطة إلى {provider}."
            break
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run()
