# app.py
from flask import Flask, request, redirect, url_for, render_template, flash
from jinja2 import DictLoader
import json, os

app = Flask(__name__)
app.secret_key = "change-me"
DATA_FILE = "students.json"

# ---------- Data helpers ----------
def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_students(): return load_data()
def get_student(roll): return load_data().get(roll)
def upsert_student(stu):
    data = load_data()
    data[stu["roll_number"]] = stu
    save_data(data)
def delete_student(roll):
    data = load_data()
    if roll in data:
        del data[roll]
        save_data(data)

# ---------- Templates (as strings) ----------
BASE = r"""
{% macro shell(title, body) -%}{%- endmacro -%}
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{{ title or "Students" }}</title>
  <style>
    :root { --bg:#0b1020; --card:#11182c; --muted:#9fb0d9; --text:#e9eefc; --accent:#4f8cff; --accent2:#37d5a4; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: system-ui, Arial, sans-serif; background: linear-gradient(180deg, #0b1020, #0b1228 55%, #0b1020); color: var(--text); }
    header { padding:18px 22px; border-bottom: 1px solid #1d2747; display:flex; gap:12px; align-items:center; }
    header a { color: var(--text); text-decoration: none; font-weight: 600; }
    .brand { font-weight:800; letter-spacing: .4px; }
    .wrap { max-width: 960px; margin: 32px auto; padding: 0 16px; }
    .card { background: var(--card); border:1px solid #1b2442; border-radius:14px; padding:18px; box-shadow: 0 8px 24px rgba(0,0,0,.25); }
    .row { display:flex; gap:14px; flex-wrap: wrap; }
    .row > * { flex:1 1 240px; }
    table { width:100%; border-collapse: collapse; margin-top: 6px; }
    th, td { padding: 10px 12px; border-bottom: 1px solid #1c2746; text-align:left; }
    th { color: #bcd0ff; font-weight:700; }
    .btn { display:inline-block; padding:8px 12px; border-radius:10px; border:1px solid #2a3a6a; background:#132046; color:#eaf2ff; text-decoration:none; font-weight:600; }
    .btn:hover { filter: brightness(1.1); }
    .btn-primary { background: linear-gradient(90deg, var(--accent), #7aa8ff); border-color:#3366cc; }
    .btn-ghost { background: transparent; }
    .btn-danger { background: linear-gradient(90deg, #ff5166, #ff8a7a); border-color:#b43b4a; }
    form .field { display:flex; flex-direction:column; gap:6px; margin-bottom:12px; }
    input, select { width:100%; padding:10px 12px; border-radius:10px; border:1px solid #2a3a6a; background:#0f1831; color:#eaf2ff; }
    label { color:#c7d6ff; font-weight:600; }
    .grid-2 { display:grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap:14px; }
    @media (max-width:700px) { .grid-2 { grid-template-columns: 1fr; } }
    .muted { color: var(--muted); font-size:.95rem; }
    .flash { margin: 12px 0; padding:10px 12px; background:#0f2b50; border:1px solid #234a8a; border-radius:10px; }
  </style>
</head>
<body>
  <header>
    <a class="brand" href="{{ url_for('list_students') }}">Alfurqan • Students</a>
    <a href="{{ url_for('new_student') }}">New</a>
    <a href="{{ url_for('list_students') }}">All</a>
  </header>
  <div class="wrap">
    {% with messages = get_flashed_messages() %}
      {% if messages %}
        <div class="flash card">{% for m in messages %}<div>{{ m }}</div>{% endfor %}</div>
      {% endif %}
    {% endwith %}
    {% block body %}{% endblock %}
  </div>
</body>
</html>
"""

LIST_TPL = r"""
{% extends 'base.html' %}
{% block body %}
  <div class="card">
    <div class="row" style="justify-content: space-between; align-items:center;">
      <h2 style="margin:0;">Students</h2>
      <a class="btn btn-primary" href="{{ url_for('new_student') }}">+ Register Student</a>
    </div>
    <p class="muted">Manage students — create, view, edit, or delete.</p>

    {% if not students %}
      <p class="muted">No students yet. Click “Register Student”.</p>
    {% else %}
      <table>
        <thead>
          <tr>
            <th>Roll</th><th>Name</th><th>Parent</th><th>Age</th><th>School</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {% for r, s in students.items() %}
          <tr>
            <td>{{ s["roll_number"] }}</td>
            <td><a class="btn btn-ghost" href="{{ url_for('view_student', roll_number=r) }}">{{ s["name"] }}</a></td>
            <td>{{ s["parent"] }}</td>
            <td>{{ s["age"] }}</td>
            <td>{{ s["school"] }}</td>
            <td style="display:flex; gap:8px;">
              <a class="btn" href="{{ url_for('edit_student', roll_number=r) }}">Edit</a>
              <form method="post" action="{{ url_for('update_or_delete_student', roll_number=r) }}" onsubmit="return confirm('Delete this student?');">
                <input type="hidden" name="_method" value="DELETE"/>
                <button class="btn btn-danger" type="submit">Delete</button>
              </form>
            </td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    {% endif %}
  </div>
{% endblock %}
"""

FORM_TPL = r"""
{% extends 'base.html' %}
{% block body %}
  <div class="card">
    <h2 style="margin-top:0;">{{ heading }}</h2>
    <form method="post" action="{{ action }}">
      {% if method_override %}<input type="hidden" name="_method" value="{{ method_override }}" />{% endif %}

      <div class="grid-2">
        <div class="field">
          <label>Roll Number</label>
          <input name="roll_number" required value="{{ stu.roll_number if stu else '' }}" {{ 'readonly' if lock_roll else '' }}>
          <div class="muted">Unique ID for student (e.g. 2521694)</div>
        </div>
        <div class="field">
          <label>Student Name</label>
          <input name="name" required value="{{ stu.name if stu else '' }}">
        </div>

        <div class="field">
          <label>Parent</label>
          <input name="parent" required value="{{ stu.parent if stu else '' }}">
        </div>
        <div class="field">
          <label>Age</label>
          <input name="age" type="number" min="1" max="120" required value="{{ stu.age if stu else '' }}">
        </div>

        <div class="field">
          <label>Place of Birth</label>
          <input name="place_of_birth" required value="{{ stu.place_of_birth if stu else '' }}">
        </div>
        <div class="field">
          <label>Address</label>
          <input name="address" required value="{{ stu.address if stu else '' }}">
        </div>

        <div class="field">
          <label>School</label>
          <input name="school" required value="{{ stu.school if stu else '' }}">
        </div>
      </div>

      <div style="display:flex; gap:10px; margin-top:10px;">
        <button class="btn btn-primary" type="submit">{{ submit_label }}</button>
        <a class="btn" href="{{ url_for('list_students') }}">Cancel</a>
      </div>
    </form>
  </div>
{% endblock %}
"""

VIEW_TPL = r"""
{% extends 'base.html' %}
{% block body %}
  <div class="card">
    <h2 style="margin-top:0;">Student • {{ stu.name }}</h2>
    <div class="grid-2">
      <div><strong>Roll Number:</strong> {{ stu.roll_number }}</div>
      <div><strong>Parent:</strong> {{ stu.parent }}</div>
      <div><strong>Age:</strong> {{ stu.age }}</div>
      <div><strong>School:</strong> {{ stu.school }}</div>
      <div><strong>Place of Birth:</strong> {{ stu.place_of_birth }}</div>
      <div><strong>Address:</strong> {{ stu.address }}</div>
    </div>

    <div style="display:flex; gap:8px; margin-top:14px;">
      <a class="btn" href="{{ url_for('edit_student', roll_number=stu.roll_number) }}">Edit</a>
      <form method="post" action="{{ url_for('update_or_delete_student', roll_number=stu.roll_number) }}" onsubmit="return confirm('Delete this student?');">
        <input type="hidden" name="_method" value="DELETE"/>
        <button class="btn btn-danger" type="submit">Delete</button>
      </form>
      <a class="btn btn-ghost" href="{{ url_for('list_students') }}">Back</a>
    </div>
  </div>
{% endblock %}
"""

# Register templates in a DictLoader so {%- extends 'base.html' -%} works
app.jinja_loader = DictLoader({
    "base.html": BASE,
    "list.html": LIST_TPL,
    "form.html": FORM_TPL,
    "view.html": VIEW_TPL,
})

# ---------- Routes ----------
@app.route("/")
def home():
    return redirect(url_for("list_students"))

@app.route("/students")
def list_students():
    return render_template("list.html", students=get_students(), title="Students")

@app.route("/students/new")
def new_student():
    return render_template(
        "form.html",
        heading="Register Student",
        action=url_for("create_student"),
        method_override=None,
        stu=None,
        submit_label="Create",
        lock_roll=False,
        title="New Student",
    )

@app.route("/students", methods=["POST"])
def create_student():
    form = request.form
    roll = form.get("roll_number", "").strip()
    if not roll:
        flash("Roll number is required.")
        return redirect(url_for("new_student"))

    data = get_students()
    if roll in data:
        flash(f"Roll {roll} already exists.")
        return redirect(url_for("new_student"))

    stu = {
        "roll_number": roll,
        "name": form.get("name", "").strip(),
        "parent": form.get("parent", "").strip(),
        "age": form.get("age", "").strip(),
        "place_of_birth": form.get("place_of_birth", "").strip(),
        "address": form.get("address", "").strip(),
        "school": form.get("school", "").strip(),
    }
    upsert_student(stu)
    flash(f"Student {stu['name']} (Roll {roll}) created.")
    return redirect(url_for("list_students"))

@app.route("/students/<roll_number>")
def view_student(roll_number):
    stu = get_student(roll_number)
    if not stu:
        flash("Student not found.")
        return redirect(url_for("list_students"))
    class Obj(dict): __getattr__ = dict.get
    return render_template("view.html", stu=Obj(stu), title=f"Student {roll_number}")

@app.route("/students/<roll_number>/edit")
def edit_student(roll_number):
    stu = get_student(roll_number)
    if not stu:
        flash("Student not found.")
        return redirect(url_for("list_students"))
    class Obj(dict): __getattr__ = dict.get
    return render_template(
        "form.html",
        heading="Edit Student",
        action=url_for("update_or_delete_student", roll_number=roll_number),
        method_override="PUT",
        stu=Obj(stu),
        submit_label="Save Changes",
        lock_roll=True,
        title=f"Edit {roll_number}",
    )

@app.route("/students/<roll_number>", methods=["POST"])
def update_or_delete_student(roll_number):
    method = request.form.get("_method", "").upper()
    if method == "DELETE":
        delete_student(roll_number)
        flash(f"Deleted student with Roll {roll_number}.")
        return redirect(url_for("list_students"))

    if method == "PUT":
        form = request.form
        stu = get_student(roll_number)
        if not stu:
            flash("Student not found.")
            return redirect(url_for("list_students"))
        stu.update({
            "name": form.get("name", "").strip(),
            "parent": form.get("parent", "").strip(),
            "age": form.get("age", "").strip(),
            "place_of_birth": form.get("place_of_birth", "").strip(),
            "address": form.get("address", "").strip(),
            "school": form.get("school", "").strip(),
        })
        upsert_student(stu)
        flash(f"Updated student {stu['name']} (Roll {roll_number}).")
        return redirect(url_for("view_student", roll_number=roll_number))

    flash("Unsupported action.")
    return redirect(url_for("list_students"))

if __name__ == "__main__":
    app.run(debug=True)
