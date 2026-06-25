"""
云朵收集馆 · 后端服务器
Flask — 双模式：本地 JSON / Railway PostgreSQL
当环境变量 DATABASE_URL 存在时自动使用 PostgreSQL
"""

import os
import json
import uuid
import base64
import mimetypes
from datetime import datetime, timezone

from flask import Flask, request, jsonify, send_from_directory

# ==========================================
# 配置
# ==========================================
DATA_FILE = "photos.json"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "cloudadmin")
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'}

# Railway 会自动设置 PORT 和 DATABASE_URL
PORT = int(os.environ.get("PORT", 8080))
DATABASE_URL = os.environ.get("DATABASE_URL", "")

app = Flask(__name__, static_folder=".", static_url_path="")

# ==========================================
# 工具函数
# ==========================================

def image_to_base64(file_storage):
    """将上传的文件转为 Base64 data URL"""
    raw = file_storage.read()
    if len(raw) > MAX_FILE_SIZE:
        raise ValueError("文件过大，最大允许 %dMB" % (MAX_FILE_SIZE // 1024 // 1024))

    mime_type, _ = mimetypes.guess_type(file_storage.filename)
    if not mime_type:
        mime_type = "image/jpeg"

    b64 = base64.b64encode(raw).decode("ascii")
    return "data:%s;base64,%s" % (mime_type, b64)

def allowed_file(filename):
    _, ext = os.path.splitext(filename.lower())
    return ext in ALLOWED_EXTENSIONS

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# ==========================================
# PostgreSQL 数据层（Railway 生产模式）
# ==========================================

USE_PG = bool(DATABASE_URL)

if USE_PG:
    import psycopg2
    import psycopg2.extras

    def get_db():
        """获取数据库连接"""
        conn = psycopg2.connect(DATABASE_URL, sslmode="require")
        return conn

    def init_db():
        """创建表（如不存在）"""
        conn = get_db()
        try:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS photos (
                    id TEXT PRIMARY KEY,
                    src TEXT NOT NULL,
                    type TEXT NOT NULL DEFAULT 'other',
                    title TEXT DEFAULT '',
                    note TEXT DEFAULT '',
                    created_at TEXT DEFAULT ''
                )
            """)
            conn.commit()
            cur.close()
        finally:
            conn.close()

    def pg_load_photos(filter_type=None):
        conn = get_db()
        try:
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            if filter_type and filter_type != "all":
                cur.execute(
                    "SELECT * FROM photos WHERE type = %s ORDER BY created_at DESC",
                    (filter_type,)
                )
            else:
                cur.execute("SELECT * FROM photos ORDER BY created_at DESC")
            rows = cur.fetchall()
            cur.close()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def pg_add_photo(photo):
        conn = get_db()
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO photos (id, src, type, title, note, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (photo["id"], photo["src"], photo["type"],
                 photo["title"], photo["note"], photo["created_at"])
            )
            conn.commit()
            cur.close()
        finally:
            conn.close()

    def pg_delete_photo(photo_id):
        conn = get_db()
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM photos WHERE id = %s", (photo_id,))
            deleted = cur.rowcount
            conn.commit()
            cur.close()
            return deleted > 0
        finally:
            conn.close()

    def pg_get_stats():
        conn = get_db()
        try:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) AS total FROM photos")
            total = cur.fetchone()[0]
            cur.execute("SELECT COUNT(DISTINCT type) AS cats FROM photos")
            cats = cur.fetchone()[0]
            cur.close()
            return total, cats
        finally:
            conn.close()

    def pg_has_data():
        conn = get_db()
        try:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM photos")
            count = cur.fetchone()[0]
            cur.close()
            return count > 0
        finally:
            conn.close()

    def pg_seed_defaults():
        """如果数据库为空则写入默认数据"""
        if pg_has_data():
            return
        conn = get_db()
        try:
            cur = conn.cursor()
            for p in DEFAULT_PHOTOS:
                cur.execute(
                    "INSERT INTO photos (id, src, type, title, note, created_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (p["id"], p["src"], p["type"], p["title"], p["note"], p["created_at"])
                )
            conn.commit()
            cur.close()
            print(">> 已写入 %d 条默认云朵数据" % len(DEFAULT_PHOTOS))
        finally:
            conn.close()

# ==========================================
# JSON 数据层（本地开发模式）
# ==========================================

def json_load_photos(filter_type=None):
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            rows = json.load(f)
    except (json.JSONDecodeError, IOError):
        return []
    if filter_type and filter_type != "all":
        rows = [p for p in rows if p.get("type") == filter_type]
    # 按时间降序
    rows.sort(key=lambda p: p.get("created_at", ""), reverse=True)
    return rows

def json_save_photos(photos):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(photos, f, ensure_ascii=False, indent=2)

def json_add_photo(photo):
    photos = json_load_photos()
    photos.insert(0, photo)
    json_save_photos(photos)

def json_delete_photo(photo_id):
    photos = json_load_photos()
    before = len(photos)
    photos = [p for p in photos if p["id"] != photo_id]
    if len(photos) < before:
        json_save_photos(photos)
        return True
    return False

def json_get_stats():
    photos = json_load_photos()
    types = set(p.get("type", "other") for p in photos)
    return len(photos), len(types)

def ensure_initial_data():
    if not os.path.exists(DATA_FILE):
        json_save_photos(DEFAULT_PHOTOS)
        print(">> 已创建 %s 并写入 %d 条默认数据" % (DATA_FILE, len(DEFAULT_PHOTOS)))

# ==========================================
# 统一数据接口
# ==========================================

def load_photos(filter_type=None):
    if USE_PG:
        return pg_load_photos(filter_type)
    return json_load_photos(filter_type)

def add_photo(photo):
    if USE_PG:
        return pg_add_photo(photo)
    return json_add_photo(photo)

def delete_photo_by_id(photo_id):
    if USE_PG:
        return pg_delete_photo(photo_id)
    return json_delete_photo(photo_id)

def get_stats():
    if USE_PG:
        return pg_get_stats()
    return json_get_stats()

# ==========================================
# 默认示例数据
# ==========================================
DEFAULT_PHOTOS = [
  { "id": "d1",  "type": "cumulus", "title": "晴空积云",   "note": "夏日午后的棉花糖云朵",              "src": "https://images.unsplash.com/photo-1504608524841-42fe6f032b4b?w=600&q=80", "created_at": "2025-06-01T12:00:00Z" },
  { "id": "d2",  "type": "cumulus", "title": "草原上的云", "note": "广袤草原上飘过的积云",              "src": "https://images.unsplash.com/photo-1534088568595-a33ab7882b2e?w=600&q=80", "created_at": "2025-06-02T12:00:00Z" },
  { "id": "d3",  "type": "stratus", "title": "迷雾晨光",   "note": "清晨弥漫的层云",                    "src": "https://images.unsplash.com/photo-1561484930-998b6a7b22e8?w=600&q=80", "created_at": "2025-06-03T12:00:00Z" },
  { "id": "d4",  "type": "stratus", "title": "云海翻涌",   "note": "山巅俯瞰云海",                      "src": "https://images.unsplash.com/photo-1501630834273-4b5604d2ee31?w=600&q=80", "created_at": "2025-06-04T12:00:00Z" },
  { "id": "d5",  "type": "cirrus",  "title": "高空卷云",   "note": "高空中轻盈的卷云",                  "src": "https://images.unsplash.com/photo-1597230991531-8876b54b0c5c?w=600&q=80", "created_at": "2025-06-05T12:00:00Z" },
  { "id": "d6",  "type": "cirrus",  "title": "暮色余晖",   "note": "黄昏时分的卷云",                    "src": "https://images.unsplash.com/photo-1527481138388-31827a7c94d5?w=600&q=80", "created_at": "2025-06-06T12:00:00Z" },
  { "id": "d7",  "type": "nimbus",  "title": "暴雨将至",   "note": "厚重的雨云压境",                    "src": "https://images.unsplash.com/photo-1506102383123-c8ef1e8723db?w=600&q=80", "created_at": "2025-06-07T12:00:00Z" },
  { "id": "d8",  "type": "nimbus",  "title": "雷雨云",     "note": "暴风雨来临前的天空",                "src": "https://images.unsplash.com/photo-1470071459604-7b8ec44ff0e0?w=600&q=80", "created_at": "2025-06-08T12:00:00Z" },
  { "id": "d9",  "type": "other",   "title": "火烧云",     "note": "日落时绚丽的火烧云",                "src": "https://images.unsplash.com/photo-1530908295418-a12e326966ba?w=600&q=80", "created_at": "2025-06-09T12:00:00Z" },
  { "id": "d10", "type": "other",   "title": "彩虹与云",   "note": "雨后彩虹穿过云层",                  "src": "https://images.unsplash.com/photo-1562095241-8c6714fd4178?w=600&q=80", "created_at": "2025-06-10T12:00:00Z" },
  { "id": "d11", "type": "cumulus", "title": "飞行视角",   "note": "飞机窗外看到的云海",                "src": "https://images.unsplash.com/photo-1520517601640-32ec514e4a15?w=600&q=80", "created_at": "2025-06-11T12:00:00Z" },
  { "id": "d12", "type": "stratus", "title": "山谷晨雾",   "note": "晨雾如纱般笼罩山谷",                "src": "https://images.unsplash.com/photo-1560493676-04071c5f467b?w=600&q=80", "created_at": "2025-06-12T12:00:00Z" }
]

# ==========================================
# API 路由
# ==========================================

@app.route("/api/photos", methods=["GET"])
def list_photos():
    filter_type = request.args.get("type")
    photos = load_photos(filter_type)
    return jsonify({"ok": True, "photos": photos, "total": len(photos)})


@app.route("/api/photos", methods=["POST"])
def upload_photo():
    try:
        new_id = str(uuid.uuid4())[:8]
        photo_type = request.form.get("type", "other")
        title = request.form.get("title", "").strip()
        note = request.form.get("note", "").strip()

        if "file" in request.files:
            file = request.files["file"]
            if file.filename and allowed_file(file.filename):
                src = image_to_base64(file)
            else:
                return jsonify({"ok": False, "error": "不支持的文件格式，允许: jpg/png/gif/webp"}), 400
        elif request.form.get("url"):
            src = request.form["url"].strip()
        else:
            return jsonify({"ok": False, "error": "请提供照片文件或链接"}), 400

        photo = {
            "id": new_id,
            "src": src,
            "type": photo_type,
            "title": title,
            "note": note,
            "created_at": now_iso()
        }

        add_photo(photo)
        return jsonify({"ok": True, "photo": photo}), 201

    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"ok": False, "error": "上传失败: %s" % str(e)}), 500


@app.route("/api/photos/<photo_id>", methods=["DELETE"])
def delete_photo(photo_id):
    password = request.args.get("password", "")
    if password != ADMIN_PASSWORD:
        return jsonify({"ok": False, "error": "管理员密码错误"}), 403

    ok = delete_photo_by_id(photo_id)
    if not ok:
        return jsonify({"ok": False, "error": "照片不存在"}), 404

    return jsonify({"ok": True, "message": "已删除"})


@app.route("/api/stats", methods=["GET"])
def stats():
    total, cats = get_stats()
    return jsonify({"ok": True, "total": total, "categories": cats})


@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(".", path)


# ==========================================
# 启动
# ==========================================

if __name__ == "__main__":
    mode = "Railway PostgreSQL" if USE_PG else "本地 JSON"
    print("=== 云朵收集馆 服务器已启动 ===")
    print("运行模式: %s" % mode)
    print("管理密码: %s (删除照片用)" % ADMIN_PASSWORD)
    print("访问地址: http://localhost:%d" % PORT)
    print("-" * 40)

    if USE_PG:
        init_db()
        pg_seed_defaults()
    else:
        ensure_initial_data()

    app.run(host="0.0.0.0", port=PORT, debug=True)
