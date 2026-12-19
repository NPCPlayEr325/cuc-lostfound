import json
import os
from datetime import datetime

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "items.json")

CATEGORIES = ["证件", "电子产品", "学习用品", "钥匙", "衣物", "其他"]

app = Flask(__name__)


def load_items():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_items(items):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def find_item(item_id):
    for item in load_items():
        if item["id"] == item_id:
            return item
    return None


@app.route("/")
def index():
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    q = request.args.get("q", "").strip()
    items = load_items()
    if status:
        items = [i for i in items if i["status"] == status]
    if category:
        items = [i for i in items if i["category"] == category]
    if q:
        items = [
            i for i in items
            if q in i["title"] or q in i["description"] or q in i["place"] or q in i["category"]
        ]
    items.sort(key=lambda i: i["id"], reverse=True)
    all_items = load_items()
    counts = {
        "待认领": sum(1 for i in all_items if i["status"] == "待认领"),
        "已认领": sum(1 for i in all_items if i["status"] == "已认领"),
    }
    return render_template(
        "index.html", items=items, status=status, category=category,
        q=q, counts=counts, categories=CATEGORIES
    )


@app.route("/item/<int:item_id>")
def item_detail(item_id):
    item = find_item(item_id)
    if not item:
        abort(404)
    claimed = request.args.get("claimed") == "1"
    published = request.args.get("published") == "1"
    return render_template("item.html", item=item, claimed=claimed, published=published)


@app.route("/publish", methods=["GET", "POST"])
def publish():
    errors = []
    form = {
        "title": "",
        "category": CATEGORIES[0],
        "place": "",
        "found_time": "",
        "description": "",
        "contact": "",
        "finder": "",
    }

    if request.method == "POST":
        for key in form:
            form[key] = request.form.get(key, "").strip()

        if len(form["title"]) < 2 or len(form["title"]) > 40:
            errors.append("物品标题需为 2~40 个字")
        if form["category"] not in CATEGORIES:
            errors.append("请选择有效的物品分类")
        if not form["place"]:
            errors.append("请填写拾取地点")
        if len(form["description"]) < 5:
            errors.append("物品描述至少写 5 个字，方便失主辨认")
        if not (5 <= len(form["contact"]) <= 30):
            errors.append("请填写 5~30 个字符的联系方式")

        if not errors:
            items = load_items()
            new_id = max([i["id"] for i in items], default=0) + 1
            items.append(
                {
                    "id": new_id,
                    "title": form["title"],
                    "category": form["category"],
                    "place": form["place"],
                    "found_time": form["found_time"] or datetime.now().strftime("%Y-%m-%d"),
                    "description": form["description"],
                    "contact": form["contact"],
                    "finder": form["finder"] or "匿名同学",
                    "status": "待认领",
                    "claimed_by": "",
                    "claimed_at": "",
                }
            )
            save_items(items)
            return redirect(url_for("item_detail", item_id=new_id, published=1))

    return render_template("publish.html", errors=errors, form=form, categories=CATEGORIES)


@app.route("/claim/<int:item_id>", methods=["GET", "POST"])
def claim(item_id):
    item = find_item(item_id)
    if not item:
        abort(404)

    errors = []
    form = {"name": "", "student_id": "", "proof": ""}

    if request.method == "POST":
        for key in form:
            form[key] = request.form.get(key, "").strip()

        if item["status"] == "已认领":
            errors.append("这件物品已经被认领了")
        if not form["name"]:
            errors.append("请填写认领人姓名")
        if not (len(form["student_id"]) == 12 and form["student_id"].isdigit()):
            errors.append("学号需为 12 位数字")
        if len(form["proof"]) < 5:
            errors.append("请描述物品特征，至少 5 个字")

        if not errors:
            items = load_items()
            for it in items:
                if it["id"] == item_id:
                    it["status"] = "已认领"
                    it["claimed_by"] = form["name"]
                    it["claimed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            save_items(items)
            return redirect(url_for("item_detail", item_id=item_id, claimed=1))

    return render_template("claim.html", item=item, errors=errors, form=form)


@app.route("/api/items")
def api_items():
    return jsonify(load_items())


@app.errorhandler(404)
def page_not_found(_error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
