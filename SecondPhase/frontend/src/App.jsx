import { useState, useEffect } from 'react'

function App() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Fetch aggregated data from our FastAPI backend
    fetch('http://localhost:8000/api/dashboard')
      .then(res => {
        if (!res.ok) throw new Error('Failed to fetch from backend Aggregator');
        return res.json();
      })
      .then(data => {
        setItems(data.data);
        setLoading(false);
      })
      .catch(err => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="loader-container">
        <div className="spinner"></div>
        <p>Loading Dashboard Data...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-container">
        <h2>⚠️ Error Loading Dashboard</h2>
        <p>{error}</p>
        <p style={{ marginTop: '1rem', fontSize: '0.9rem' }}>
          Make sure both the FastAPI Backend (port 8000) and the HW1 Server (port 8080) are running.
        </p>
      </div>
    );
  }

  return (
    <div className="app-container">
      <header className="header">
        <h1>Inventory Dashboard</h1>
        <p>Real-time data aggregated from local server and 3rd party APIs</p>
      </header>

      <div className="dashboard-grid">
        {items.map((item, index) => (
          <div className="item-card" key={item.id || index}>
            
            <div className="card-image-container">
              <span className="card-category-badge">{item.category}</span>
              <img 
                src={item.image_url} 
                alt={item.name} 
                className="card-image"
                loading="lazy"
              />
            </div>

            <div className="card-content">
              <h3 className="card-title">{item.name}</h3>
              
              <div className="card-status">
                <div className="price-container">
                  <span className="price-main">${item.price} USD</span>
                  {/* The backend aggregated the EUR rate for us */}
                  <span className="price-sub">≈ €{item.price_eur} EUR</span>
                </div>
                
                <div className="quantity">
                  📦 {item.quantity} in stock
                </div>
              </div>
            </div>

          </div>
        ))}
      </div>
    </div>
  )
}

export default App
