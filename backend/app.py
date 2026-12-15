import os
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import Column, Integer, MetaData, String, Table, URL, create_engine, delete, insert, select, update

APP_DIR = Path(__file__).resolve().parent
DATABASE_URL = os.environ.get("DATABASE_URL")

if DATABASE_URL:
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
else:
    DATABASE = Path(os.environ.get("DATABASE_PATH", APP_DIR / "patients.db"))
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        URL.create("sqlite", database=str(DATABASE)),
        connect_args={"check_same_thread": False},
    )

metadata = MetaData()
patients = Table(
    "patients",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String, nullable=False),
    Column("age", Integer, nullable=False),
    Column("gender", String, nullable=False),
    Column("ward", String, nullable=False),
    Column("department", String, nullable=False),
    Column("doctor", String, nullable=False),
    Column("admission_date", String, nullable=False),
    Column("status", String, nullable=False, default="Admitted"),
)

GENDERS = {"Female", "Male", "Other"}
WARDS = {"General", "ICU", "Emergency", "Pediatrics", "Maternity"}
DEPARTMENTS = {"Cardiology", "Neurology", "Orthopedics", "Pediatrics", "General Medicine"}
DOCTORS = {"Dr. Maya Sharma", "Dr. Arjun Patel", "Dr. Elena Morris", "Dr. Liam Chen", "Dr. Noah Wilson"}

app = Flask(__name__)
CORS(app)


def init_db():
    metadata.create_all(engine)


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
    statement = select(patients)
    search = request.args.get("search", "").strip()
    ward = request.args.get("ward", "").strip()
    department = request.args.get("department", "").strip()
    doctor = request.args.get("doctor", "").strip()

    if search:
        statement = statement.where(patients.c.name.ilike(f"%{search}%"))
    if ward:
        statement = statement.where(patients.c.ward == ward)
    if department:
        statement = statement.where(patients.c.department == department)
    if doctor:
        statement = statement.where(patients.c.doctor == doctor)
    statement = statement.order_by(patients.c.id.desc())

    with engine.connect() as connection:
        rows = connection.execute(statement).mappings().all()
    return jsonify([patient_row(row) for row in rows])


@app.post("/api/patients")
def create_patient():
    data = request.get_json(silent=True)
    validation_error = validate_patient(data)
    if validation_error:
        return jsonify(validation_error), 400

    with engine.begin() as connection:
        result = connection.execute(
            insert(patients).values(
                name=data["name"].strip(),
                age=int(float(data["age"])),
                gender=data["gender"],
                ward=data["ward"],
                department=data["department"],
                doctor=data["doctor"],
                admission_date=data["admission_date"],
                status="Admitted",
            )
        )
        patient_id = result.inserted_primary_key[0]
        row = connection.execute(
            select(patients).where(patients.c.id == patient_id)
        ).mappings().one()
    return jsonify(patient_row(row)), 201


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id):
    with engine.connect() as connection:
        row = connection.execute(
            select(patients).where(patients.c.id == patient_id)
        ).mappings().first()
    if row is None:
        return jsonify({"error": "Patient not found."}), 404
    return jsonify(patient_row(row))


@app.put("/api/patients/<int:patient_id>")
def update_patient(patient_id):
    data = request.get_json(silent=True)
    validation_error = validate_patient(data)
    if validation_error:
        return jsonify(validation_error), 400

    with engine.begin() as connection:
        existing = connection.execute(
            select(patients.c.id).where(patients.c.id == patient_id)
        ).first()
        if existing is None:
            return jsonify({"error": "Patient not found."}), 404
        connection.execute(
            update(patients)
            .where(patients.c.id == patient_id)
            .values(
                name=data["name"].strip(),
                age=int(float(data["age"])),
                gender=data["gender"],
                ward=data["ward"],
                department=data["department"],
                doctor=data["doctor"],
                admission_date=data["admission_date"],
            )
        )
        row = connection.execute(
            select(patients).where(patients.c.id == patient_id)
        ).mappings().one()
    return jsonify(patient_row(row))


@app.patch("/api/patients/<int:patient_id>/discharge")
def discharge_patient(patient_id):
    with engine.begin() as connection:
        existing = connection.execute(
            select(patients.c.id).where(patients.c.id == patient_id)
        ).first()
        if existing is None:
            return jsonify({"error": "Patient not found."}), 404
        connection.execute(
            update(patients)
            .where(patients.c.id == patient_id)
            .values(status="Discharged")
        )
        row = connection.execute(
            select(patients).where(patients.c.id == patient_id)
        ).mappings().one()
    return jsonify(patient_row(row))


@app.delete("/api/patients/<int:patient_id>")
def delete_patient(patient_id):
    with engine.begin() as connection:
        result = connection.execute(
            delete(patients).where(patients.c.id == patient_id)
        )
    if result.rowcount == 0:
        return jsonify({"error": "Patient not found."}), 404
    return "", 204


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
