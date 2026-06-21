from flask import Flask, render_template, request, jsonify, url_for, session, redirect
import os
import time
import secrets
from werkzeug.utils import secure_filename
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# مفتاح الجلسة: يقرأ من متغير بيئة في الإنتاج، ويولّد مفتاحاً عشوائياً محلياً كحل افتراضي آمن
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# مسار التخزين الدائم: يقرأ من متغير بيئة DATA_DIR (مجلد القرص الدائم على Render/Railway).
# إن لم يُحدَّد (مثل التشغيل المحلي)، يُستخدم مجلد المشروع نفسه كحل افتراضي.
DATA_DIR = os.environ.get('DATA_DIR', BASE_DIR)
os.makedirs(DATA_DIR, exist_ok=True)

# الصور والفيديوهات المرفوعة تُحفظ ضمن القرص الدائم أيضاً، وليس داخل مجلد التطبيق،
# لأن مجلد التطبيق يُستبدل بالكامل عند كل نشر جديد على المنصات السحابية.
UPLOAD_FOLDER = os.path.join(DATA_DIR, 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB حد أعلى لرفع الفيديو

# قاعدة البيانات: تُحفظ في مسار دائم على القرص (متوافقة مع Render/Railway Persistent Disk)
DB_PATH = os.path.join(DATA_DIR, 'database.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_PATH}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# حساب الإدارة المحمي (يفضّل ضبطها كمتغيرات بيئة في الإنتاج)
ADMIN_USER = os.environ.get('ADMIN_USER', 'admin')
ADMIN_PASS = os.environ.get('ADMIN_PASS', 'rawan2026')

ALLOWED_IMAGE_EXT = {'png', 'jpg', 'jpeg', 'webp', 'gif'}
ALLOWED_VIDEO_EXT = {'mp4', 'webm', 'mov'}


def allowed_file(filename, allowed_set):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_set


def unique_filename(filename):
    """يولّد اسم ملف فريد لمنع تكرار الأسماء أو استبدال ملفات بالخطأ."""
    safe = secure_filename(filename)
    stamp = int(time.time() * 1000)
    return f"{stamp}-{secrets.token_hex(4)}-{safe}"


# ───────────────────────── نماذج قاعدة البيانات ─────────────────────────

class SiteSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    site_name_part1 = db.Column(db.String(100), default="RAWAN")
    site_name_part2 = db.Column(db.String(100), default="TAHA")
    hero_image = db.Column(db.String(300), default="/static/WhatsApp Image 2026-06-18 at 13.53.14.jpeg")
    hero_video = db.Column(db.String(300), default="/static/promo_video.mp4")
    whatsapp = db.Column(db.String(300), default="https://wa.me/972590000000")
    instagram = db.Column(db.String(300), default="https://instagram.com")
    tiktok = db.Column(db.String(300), default="https://tiktok.com")

    def to_dict(self):
        return {
            "site_name_part1": self.site_name_part1,
            "site_name_part2": self.site_name_part2,
            "hero_image": self.hero_image,
            "hero_video": self.hero_video,
            "whatsapp": self.whatsapp,
            "instagram": self.instagram,
            "tiktok": self.tiktok,
        }


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Float, nullable=False, default=0)
    desc = db.Column(db.Text, default="")
    image = db.Column(db.String(300), default="")
    sizes = db.Column(db.String(300), default="")   # مخزنة كنص مفصول بفواصل
    colors = db.Column(db.String(300), default="")  # مخزنة كنص مفصول بفواصل

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "price": self.price,
            "desc": self.desc,
            "image": self.image,
            "sizes": [s for s in self.sizes.split(',') if s] if self.sizes else [],
            "colors": [c for c in self.colors.split(',') if c] if self.colors else [],
        }


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(150))
    size = db.Column(db.String(50))
    color = db.Column(db.String(50))
    customer_name = db.Column(db.String(150))
    customer_phone = db.Column(db.String(50))
    customer_location = db.Column(db.String(100))
    status = db.Column(db.String(50), default="قيد الانتظار")

    def to_dict(self):
        return {
            "id": self.id,
            "product_name": self.product_name,
            "size": self.size,
            "color": self.color,
            "customer_name": self.customer_name,
            "customer_phone": self.customer_phone,
            "customer_location": self.customer_location,
            "status": self.status,
        }


def get_settings():
    settings = SiteSettings.query.first()
    if not settings:
        settings = SiteSettings()
        db.session.add(settings)
        db.session.commit()
    return settings


with app.app_context():
    db.create_all()
    # إنشاء منتج افتراضي أول مرة فقط، حتى لا يبدو المتجر فارغاً قبل أن تضيف رواند منتجاتها
    if Product.query.count() == 0:
        db.session.add(Product(
            name="طقم صيفي فاخر متكامل",
            price=350,
            desc="إطلالة صيفية متكاملة ومحتشمة من الأناقة الهادئة والراقية، يتكون من طبقات قماشية منسدلة.",
            image="/static/WhatsApp Image 2026-06-18 at 13.53.14.jpeg",
            sizes="S,M,L",
            colors="وردي ناعم,كريمي",
        ))
        db.session.commit()
    get_settings()


# ───────────────────────── الصفحات ─────────────────────────

@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    """يعرض الملفات المرفوعة (صور/فيديوهات) من مجلد القرص الدائم بدلاً من مجلد التطبيق."""
    from flask import send_from_directory
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/')
def index():
    return render_template('index.html', settings=get_settings().to_dict())


@app.route('/admin', methods=['GET', 'POST'])
def admin_panel():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USER and password == ADMIN_PASS:
            session['logged_in'] = True
            return redirect(url_for('admin_panel'))
        else:
            return render_template('admin_login.html', error="خطأ في اسم المستخدم أو كلمة المرور")

    if not session.get('logged_in'):
        return render_template('admin_login.html')

    return render_template('admin.html', settings=get_settings().to_dict())


@app.route('/admin/logout')
def admin_logout():
    session.pop('logged_in', None)
    return redirect(url_for('admin_panel'))


# ───────────────────────── إعدادات الموقع ─────────────────────────

@app.route('/api/settings', methods=['POST'])
def update_settings():
    if not session.get('logged_in'):
        return jsonify({"success": False}), 403

    settings = get_settings()
    settings.site_name_part1 = request.form.get('site_name_part1', settings.site_name_part1)
    settings.site_name_part2 = request.form.get('site_name_part2', settings.site_name_part2)
    settings.whatsapp = request.form.get('whatsapp', settings.whatsapp)
    settings.instagram = request.form.get('instagram', settings.instagram)
    settings.tiktok = request.form.get('tiktok', settings.tiktok)

    if 'hero_image' in request.files:
        file = request.files['hero_image']
        if file and file.filename != '' and allowed_file(file.filename, ALLOWED_IMAGE_EXT):
            filename = unique_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            settings.hero_image = f"/uploads/{filename}"

    if 'hero_video' in request.files:
        file = request.files['hero_video']
        if file and file.filename != '' and allowed_file(file.filename, ALLOWED_VIDEO_EXT):
            filename = unique_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            settings.hero_video = f"/uploads/{filename}"

    db.session.commit()
    return redirect(url_for('admin_panel'))


# ───────────────────────── المنتجات ─────────────────────────

@app.route('/api/products', methods=['GET'])
def get_products():
    return jsonify([p.to_dict() for p in Product.query.order_by(Product.id.desc()).all()])


@app.route('/api/products', methods=['POST'])
def add_product():
    if not session.get('logged_in'):
        return jsonify({"success": False}), 403

    name = request.form.get('name', '').strip()
    try:
        price = float(request.form.get('price', 0))
    except ValueError:
        price = 0
    desc = request.form.get('desc', '').strip()
    sizes = ','.join(s.strip() for s in request.form.get('sizes', '').split(',') if s.strip())
    colors = ','.join(c.strip() for c in request.form.get('colors', '').split(',') if c.strip())

    image_url = get_settings().hero_image
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename != '' and allowed_file(file.filename, ALLOWED_IMAGE_EXT):
            filename = unique_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_url = f"/uploads/{filename}"

    product = Product(name=name, price=price, desc=desc, image=image_url, sizes=sizes, colors=colors)
    db.session.add(product)
    db.session.commit()
    return jsonify({"success": True, "product": product.to_dict()})


@app.route('/api/products/<int:p_id>', methods=['DELETE'])
def delete_product(p_id):
    if not session.get('logged_in'):
        return jsonify({"success": False}), 403
    product = Product.query.get(p_id)
    if product:
        db.session.delete(product)
        db.session.commit()
    return jsonify({"success": True})


# ───────────────────────── الطلبات ─────────────────────────

@app.route('/api/orders', methods=['GET'])
def get_orders():
    return jsonify([o.to_dict() for o in Order.query.order_by(Order.id.desc()).all()])


@app.route('/api/orders', methods=['POST'])
def create_order():
    data = request.json or {}
    order = Order(
        product_name=data.get('product_name'),
        size=data.get('size'),
        color=data.get('color'),
        customer_name=data.get('customer_name'),
        customer_phone=data.get('customer_phone'),
        customer_location=data.get('customer_location'),
        status="قيد الانتظار",
    )
    db.session.add(order)
    db.session.commit()
    return jsonify({"success": True})


@app.route('/api/orders/<int:o_id>/confirm', methods=['POST'])
def confirm_order(o_id):
    if not session.get('logged_in'):
        return jsonify({"success": False}), 403
    order = Order.query.get(o_id)
    if order:
        order.status = "تم التأكيد"
        db.session.commit()
    return jsonify({"success": True})


@app.route('/api/orders/<int:o_id>', methods=['DELETE'])
def delete_order(o_id):
    if not session.get('logged_in'):
        return jsonify({"success": False}), 403
    order = Order.query.get(o_id)
    if order:
        db.session.delete(order)
        db.session.commit()
    return jsonify({"success": True})


if __name__ == '__main__':
    app.run(debug=True)
