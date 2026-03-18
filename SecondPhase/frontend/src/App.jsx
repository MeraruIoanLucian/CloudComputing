import { useState, useEffect } from 'react'

const API = 'http://localhost:8000'

function App() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: '', price: '' });

  const fetchDashboard = () => {
    setLoading(true);
    fetch(`${API}/api/dashboard`)
      .then(res => {
        if (!res.ok) throw new Error('Failed to fetch from backend');
        return res.json();
      })
      .then(data => { setItems(data.data); setLoading(false); })
      .catch(err => { setError(err.message); setLoading(false); });
  };

  useEffect(() => { fetchDashboard(); }, []);

  const handleAdd = (e) => {
    e.preventDefault();
    fetch(`${API}/api/items`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: form.name,
        price: parseFloat(form.price),
        quantity: 1,
        category: 'Dogs'
      })
    })
      .then(res => { if (!res.ok) throw new Error('Failed to add'); return res.json(); })
      .then(() => { setForm({ name: '', price: '' }); setShowForm(false); fetchDashboard(); })
      .catch(err => alert(err.message));
  };

  const handleDelete = (id) => {
    if (!confirm('Remove this dog?')) return;
    fetch(`${API}/api/items/${id}`, { method: 'DELETE' })
      .then(res => { if (!res.ok) throw new Error('Failed to delete'); fetchDashboard(); })
      .catch(err => alert(err.message));
  };

  if (loading) return (
    <div className="loader-container">
      <div className="spinner"></div>
      <p>Loading...</p>
    </div>
  );

  if (error) return (
    <div className="error-container">
      <h2>⚠️ Error</h2>
      <p>{error}</p>
      <p style={{ marginTop: '1rem', fontSize: '0.9rem' }}>
        Make sure both FastAPI (port 8000) and HW1 server (port 8080) are running.
      </p>
    </div>
  );

  return (
    <div className="app-container">
      <header className="header">
        <h1>🐾 Dog Adoption</h1>
        <p>Browse available dogs with live pricing in USD &amp; EUR</p>
        <button className="add-btn" onClick={() => setShowForm(!showForm)}>
          {showForm ? '✕ Cancel' : '+ Add Dog'}
        </button>
      </header>

      {showForm && (
        <form className="add-form" onSubmit={handleAdd}>
          <input placeholder="Breed name" required value={form.name} onChange={e => setForm({...form, name: e.target.value})} />
          <input placeholder="Adoption fee (USD)" type="number" step="0.01" min="0" required value={form.price} onChange={e => setForm({...form, price: e.target.value})} />
          <button type="submit" className="submit-btn">Add Dog</button>
        </form>
      )}

      <div className="dashboard-grid">
        {items.map((item, i) => (
          <div className="item-card" key={item.id || i}>
            <div className="card-image-container">
              <img src={item.image_url} alt={item.name} className="card-image" loading="lazy" />
            </div>
            <div className="card-content">
              <h3 className="card-title">{item.name}</h3>
              <div className="card-status">
                <div className="price-container">
                  <span className="price-main">${item.price} USD</span>
                  <span className="price-sub">≈ €{item.price_eur} EUR</span>
                </div>
              </div>
              <button className="delete-btn" onClick={() => handleDelete(item.id)}>🗑 Remove</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default App
