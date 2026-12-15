import { useEffect, useMemo, useState } from 'react';

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000';

const OPTIONS = {
  genders: ['Female', 'Male', 'Other'],
  wards: ['General', 'ICU', 'Emergency', 'Pediatrics', 'Maternity'],
  departments: ['Cardiology', 'Neurology', 'Orthopedics', 'Pediatrics', 'General Medicine'],
  doctors: ['Dr. Maya Sharma', 'Dr. Arjun Patel', 'Dr. Elena Morris', 'Dr. Liam Chen', 'Dr. Noah Wilson'],
};

const emptyForm = {
  name: '',
  age: '',
  gender: '',
  ward: '',
  department: '',
  doctor: '',
  admission_date: '',
};

function today() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function validatePatient(form) {
  const errors = {};
  if (!form.name.trim()) errors.name = 'Name is required.';
  else if (!/^[A-Za-z ]+$/.test(form.name.trim())) errors.name = 'Name must contain letters only.';
  if (form.age === '' || form.age === null) errors.age = 'Age is required.';
  else if (!Number.isInteger(Number(form.age)) || Number(form.age) < 0 || Number(form.age) > 120) {
    errors.age = 'Age must be a whole number between 0 and 120.';
  }
  if (!OPTIONS.genders.includes(form.gender)) errors.gender = 'Please select a valid gender.';
  if (!OPTIONS.wards.includes(form.ward)) errors.ward = 'Please select a valid ward.';
  if (!OPTIONS.departments.includes(form.department)) errors.department = 'Please select a valid department.';
  if (!OPTIONS.doctors.includes(form.doctor)) errors.doctor = 'Please select a valid doctor.';
  if (!form.admission_date) errors.admission_date = 'Admission date is required.';
  else if (form.admission_date > today()) errors.admission_date = 'Admission date cannot be in the future.';
  return errors;
}

export default function App() {
  const [patients, setPatients] = useState([]);
  const [filters, setFilters] = useState({ search: '', ward: '', department: '', doctor: '' });
  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState('');
  const [loading, setLoading] = useState(true);

  async function loadPatients(params = {}) {
    setLoading(true);
    setApiError('');
    const query = new URLSearchParams(params);
    try {
      const response = await fetch(`${API_URL}/api/patients${query.toString() ? `?${query}` : ''}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Unable to load patients.');
      setPatients(data);
    } catch (error) {
      setApiError(error.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadPatients();
  }, []);

  useEffect(() => {
    const timeout = setTimeout(() => {
      loadPatients({
        search: filters.search,
        ward: filters.ward,
        department: filters.department,
        doctor: filters.doctor,
      });
    }, 250);
    return () => clearTimeout(timeout);
  }, [filters]);

  const counts = useMemo(() => ({
    admitted: patients.filter((patient) => patient.status === 'Admitted').length,
    discharged: patients.filter((patient) => patient.status === 'Discharged').length,
  }), [patients]);

  function openAdd() {
    setEditingId(null);
    setForm(emptyForm);
    setErrors({});
    setApiError('');
    setModalOpen(true);
  }

  function openEdit(patient) {
    setEditingId(patient.id);
    setForm({
      name: patient.name,
      age: String(patient.age),
      gender: patient.gender,
      ward: patient.ward,
      department: patient.department,
      doctor: patient.doctor,
      admission_date: patient.admission_date,
    });
    setErrors({});
    setApiError('');
    setModalOpen(true);
  }

  function updateField(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
    setErrors((current) => ({ ...current, [name]: undefined }));
  }

  async function submitPatient(event) {
    event.preventDefault();
    const nextErrors = validatePatient(form);
    setErrors(nextErrors);
    setApiError('');
    if (Object.keys(nextErrors).length) return;

    const payload = { ...form, age: Number(form.age) };
    const endpoint = editingId ? `/api/patients/${editingId}` : '/api/patients';
    try {
      const response = await fetch(`${API_URL}${endpoint}`, {
        method: editingId ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Unable to save patient.');
      setModalOpen(false);
      loadPatients(filters);
    } catch (error) {
      setApiError(error.message);
    }
  }

  async function deletePatient(patient) {
    if (!window.confirm(`Delete ${patient.name}? This action cannot be undone.`)) return;
    try {
      const response = await fetch(`${API_URL}/api/patients/${patient.id}`, { method: 'DELETE' });
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.error || 'Unable to delete patient.');
      }
      loadPatients(filters);
    } catch (error) {
      setApiError(error.message);
    }
  }

  async function dischargePatient(patient) {
    try {
      const response = await fetch(`${API_URL}/api/patients/${patient.id}/discharge`, { method: 'PATCH' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Unable to discharge patient.');
      loadPatients(filters);
    } catch (error) {
      setApiError(error.message);
    }
  }

  function clearFilters() {
    setFilters({ search: '', ward: '', department: '', doctor: '' });
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">PM</div>
          <div>
            <h1>Patient Management</h1>
            <p>Admission dashboard</p>
          </div>
        </div>
        <button className="primary-button" onClick={openAdd}>+ Add Patient</button>
      </header>

      <main>
        <section className="stats-grid" aria-label="Patient summary">
          <div className="stat-card">
            <span className="stat-icon teal">A</span>
            <div><p>Total patients</p><strong>{patients.length}</strong></div>
          </div>
          <div className="stat-card">
            <span className="stat-icon blue">D</span>
            <div><p>Admitted</p><strong>{counts.admitted}</strong></div>
          </div>
          <div className="stat-card">
            <span className="stat-icon green">✓</span>
            <div><p>Discharged</p><strong>{counts.discharged}</strong></div>
          </div>
        </section>

        <section className="patient-section">
          <div className="section-heading">
            <div><h2>Patient Records</h2><p>{patients.length} records found</p></div>
          </div>

          <div className="filters">
            <label className="search-box">
              <span aria-hidden="true">⌕</span>
              <input
                type="search"
                placeholder="Search by patient name..."
                value={filters.search}
                onChange={(event) => setFilters({ ...filters, search: event.target.value })}
              />
            </label>
            <select value={filters.ward} onChange={(event) => setFilters({ ...filters, ward: event.target.value })}>
              <option value="">All Wards</option>
              {OPTIONS.wards.map((value) => <option key={value}>{value}</option>)}
            </select>
            <select value={filters.department} onChange={(event) => setFilters({ ...filters, department: event.target.value })}>
              <option value="">All Departments</option>
              {OPTIONS.departments.map((value) => <option key={value}>{value}</option>)}
            </select>
            <select value={filters.doctor} onChange={(event) => setFilters({ ...filters, doctor: event.target.value })}>
              <option value="">All Doctors</option>
              {OPTIONS.doctors.map((value) => <option key={value}>{value}</option>)}
            </select>
            <button className="clear-button" onClick={clearFilters}>Clear</button>
          </div>

          {apiError && <div className="alert error" role="alert">{apiError}</div>}

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Patient</th><th>Age / Gender</th><th>Ward</th><th>Department</th>
                  <th>Doctor</th><th>Admission Date</th><th>Status</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr><td colSpan="8" className="empty-state">Loading patients...</td></tr>
                ) : patients.length === 0 ? (
                  <tr><td colSpan="8" className="empty-state">No patients found.</td></tr>
                ) : patients.map((patient) => (
                  <tr key={patient.id}>
                    <td><strong>{patient.name}</strong></td>
                    <td>{patient.age} / {patient.gender}</td>
                    <td>{patient.ward}</td>
                    <td>{patient.department}</td>
                    <td>{patient.doctor}</td>
                    <td>{patient.admission_date}</td>
                    <td><span className={`status ${patient.status.toLowerCase()}`}>{patient.status}</span></td>
                    <td>
                      <div className="actions">
                        <button className="icon-button" title="Edit patient" onClick={() => openEdit(patient)}>Edit</button>
                        {patient.status === 'Admitted' && (
                          <button className="icon-button discharge" title="Mark discharged" onClick={() => dischargePatient(patient)}>Discharge</button>
                        )}
                        <button className="icon-button delete" title="Delete patient" onClick={() => deletePatient(patient)}>Delete</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </main>

      {modalOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setModalOpen(false);
        }}>
          <section className="modal" role="dialog" aria-modal="true" aria-labelledby="patient-form-title">
            <div className="modal-header">
              <div>
                <h2 id="patient-form-title">{editingId ? 'Edit Patient' : 'Add New Patient'}</h2>
                <p>{editingId ? 'Update patient admission details' : 'Enter patient admission details'}</p>
              </div>
              <button className="close-button" aria-label="Close" onClick={() => setModalOpen(false)}>×</button>
            </div>
            {apiError && <div className="alert error" role="alert">{apiError}</div>}
            <form onSubmit={submitPatient} noValidate>
              <div className="form-grid">
                <Field label="Name" error={errors.name}>
                  <input name="name" value={form.name} onChange={updateField} placeholder="Enter patient name" />
                </Field>
                <Field label="Age" error={errors.age}>
                  <input name="age" type="number" min="0" max="120" value={form.age} onChange={updateField} placeholder="Enter age" />
                </Field>
                <SelectField label="Gender" name="gender" value={form.gender} options={OPTIONS.genders} onChange={updateField} error={errors.gender} />
                <SelectField label="Ward" name="ward" value={form.ward} options={OPTIONS.wards} onChange={updateField} error={errors.ward} />
                <SelectField label="Department" name="department" value={form.department} options={OPTIONS.departments} onChange={updateField} error={errors.department} />
                <SelectField label="Doctor" name="doctor" value={form.doctor} options={OPTIONS.doctors} onChange={updateField} error={errors.doctor} />
                <Field label="Admission Date" error={errors.admission_date}>
                  <input name="admission_date" type="date" max={today()} value={form.admission_date} onChange={updateField} />
                </Field>
              </div>
              <div className="modal-actions">
                <button type="button" className="secondary-button" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="primary-button">{editingId ? 'Save Changes' : 'Add Patient'}</button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}

function Field({ label, error, children }) {
  return (
    <label className="form-field">
      <span>{label} <em>*</em></span>
      {children}
      {error && <small>{error}</small>}
    </label>
  );
}

function SelectField({ label, name, value, options, onChange, error }) {
  return (
    <Field label={label} error={error}>
      <select name={name} value={value} onChange={onChange}>
        <option value="">Select {label.toLowerCase()}</option>
        {options.map((option) => <option key={option}>{option}</option>)}
      </select>
    </Field>
  );
}
