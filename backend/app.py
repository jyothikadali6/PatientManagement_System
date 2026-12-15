import os
import sqlite3
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

APP_DIR = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("DATABASE_PATH", APP_DIR / "patients.db"))

GENDERS = {"Female", "Male", "Other"}
WARDS = {"General", "ICU", "Emergency", "Pediatrics", "Maternity"}
DEPARTMENTS = {"Cardiology", "Neurology", "Orthopedics", "Pediatrics", "General Medicine"}
DOCTORS = {"Dr. Maya Sharma", "Dr. Arjun Patel", "Dr. Elena Morris", "Dr. Liam Chen", "Dr. Noah Wilson"}

app = Flask(__name__)
CORS(app)


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with get_db() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                gender TEXT NOT NULL,
                ward TEXT NOT NULL,
                department TEXT NOT NULL,
                doctor TEXT NOT NULL,
                admission_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Admitted'
            )
            """
        )


def patient_row(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "age": row["age"],
        "gender": row["gender"],
        "ward": row["ward"],
        "department": row["department"],
        "doctor": row["doctor"],
        "admission_date": row["admission_date"],
        "status": row["status"],
    }


def validate_patient(data, require_status=False):
    errors = {}
    if not isinstance(data, dict):
        return {"error": "Request body must be a JSON object."}

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errors["name"] = "Name is required."
    elif not name.strip().replace(" ", "").isalpha() or not name.strip().isascii():
        errors["name"] = "Name must contain letters only."

    age = data.get("age")
    if age is None or age == "" or isinstance(age, bool):
        errors["age"] = "Age is required."
    else:
        try:
            age_number = float(age)
            if not age_number.is_integer():
                raise ValueError
            age_number = int(age_number)
        except (TypeError, ValueError):
            age_number = -1
        if age_number < 0 or age_number > 120:
            errors["age"] = "Age must be a whole number between 0 and 120."

    if data.get("gender") not in GENDERS:
        errors["gender"] = "Please select a valid gender."
    if data.get("ward") not in WARDS:
        errors["ward"] = "Please select a valid ward."
    if data.get("department") not in DEPARTMENTS:
        errors["department"] = "Please select a valid department."
    if data.get("doctor") not in DOCTORS:
        errors["doctor"] = "Please select a valid doctor."

    admission_date = data.get("admission_date")
    if not admission_date:
        errors["admission_date"] = "Admission date is required."
    else:
        try:
            parsed_date = date.fromisoformat(admission_date)
            if parsed_date > date.today():
                errors["admission_date"] = "Admission date cannot be in the future."
        except (TypeError, ValueError):
            errors["admission_date"] = "Admission date must be a valid date."

    if require_status and data.get("status") not in {"Admitted", "Discharged"}:
        errors["status"] = "Status must be Admitted or Discharged."

    if errors:
        return {"error": "Invalid patient data.", "fields": errors}
    return None


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/options")
def options():
    return jsonify({
        "genders": sorted(GENDERS),
        "wards": sorted(WARDS),
        "departments": sorted(DEPARTMENTS),
        "doctors": sorted(DOCTORS),
    })


@app.get("/api/patients")
def list_patients():
    search = request.args.get("search", "").strip()
    ward = request.args.get("ward", "").strip()
    department = request.args.get("department", "").strip()
    doctor = request.args.get("doctor", "").strip()

    clauses = []
    parameters = []
    if search:
        clauses.append("name LIKE ?")
        parameters.append(f"%{search}%")
    if ward:
        clauses.append("ward = ?")
        parameters.append(ward)
    if department:
        clauses.append("department = ?")
        parameters.append(department)
    if doctor:
        clauses.append("doctor = ?")
        parameters.append(doctor)

    query = "SELECT * FROM patients"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id DESC"

    with get_db() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return jsonify([patient_row(row) for row in rows])


@app.post("/api/patients")
def create_patient():
    data = request.get_json(silent=True)
    validation_error = validate_patient(data)
    if validation_error:
        return jsonify(validation_error), 400

    with get_db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO patients
            (name, age, gender, ward, department, doctor, admission_date, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Admitted')
            """,
            (
                data["name"].strip(),
                int(float(data["age"])),
                data["gender"],
                data["ward"],
                data["department"],
                data["doctor"],
                data["admission_date"],
            ),
        )
        row = connection.execute("SELECT * FROM patients WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return jsonify(patient_row(row)), 201


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id):
    with get_db() as connection:
        row = connection.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Patient not found."}), 404
    return jsonify(patient_row(row))


@app.put("/api/patients/<int:patient_id>")
def update_patient(patient_id):
    data = request.get_json(silent=True)
    validation_error = validate_patient(data)
    if validation_error:
        return jsonify(validation_error), 400

    with get_db() as connection:
        existing = connection.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if existing is None:
            return jsonify({"error": "Patient not found."}), 404
        connection.execute(
            """
            UPDATE patients
            SET name = ?, age = ?, gender = ?, ward = ?, department = ?, doctor = ?, admission_date = ?
            WHERE id = ?
            """,
            (
                data["name"].strip(),
                int(float(data["age"])),
                data["gender"],
                data["ward"],
                data["department"],
                data["doctor"],
                data["admission_date"],
                patient_id,
            ),
        )
        row = connection.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    return jsonify(patient_row(row))


@app.patch("/api/patients/<int:patient_id>/discharge")
def discharge_patient(patient_id):
    with get_db() as connection:
        existing = connection.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if existing is None:
            return jsonify({"error": "Patient not found."}), 404
        connection.execute("UPDATE patients SET status = 'Discharged' WHERE id = ?", (patient_id,))
        row = connection.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    return jsonify(patient_row(row))


@app.delete("/api/patients/<int:patient_id>")
def delete_patient(patient_id):
    with get_db() as connection:
        cursor = connection.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    if cursor.rowcount == 0:
        return jsonify({"error": "Patient not found."}), 404
    return "", 204


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
