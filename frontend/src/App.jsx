
import { useEffect, useState } from 'react';
import {
  BrowserRouter,
  Link,
  Navigate,
  Route,
  Routes,
} from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import Practice from './pages/Practice';

const API =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

function Home() {
  const [apiStatus, setApiStatus] = useState('Checking API...');
  const [dbStatus, setDbStatus] = useState('—');
  const { user } = useAuth();

  useEffect(() => {
    let active = true;

    fetch(`${API}/health/`)
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) throw new Error('Health check failed');
        return data;
      })
      .then((data) => {
        if (active) {
          setApiStatus('Connected');
          setDbStatus(data.database ?? 'Connected');
        }
      })
      .catch(() => {
        if (active) {
          setApiStatus('Not connected');
          setDbStatus('Unavailable');
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <main className="page">
      <nav className="nav">
        <div className="mark">DI</div>
        <b>DevInterview</b>
        {/* <span className="tag">INDEPENDENT PROJECT</span> */}
        {user ? (
          <Link className="nav-link" to="/dashboard">Dashboard</Link>
        ) : (
          <div className="nav-actions">
            <Link className="nav-link" to="/login">Sign in</Link>
            <Link className="nav-cta" to="/register">Get started</Link>
          </div>
        )}
      </nav>

      <section className="hero">
        <p className="eyebrow">YOUR INTERVIEW PREPARATION SPACE</p>
        <h1>Build skills.<br /><span>Land the role.</span></h1>
        <p className="intro">
          A focused place to practise programming, data structures, databases,
          system design, and real-world technical interviews.
        </p>

        <div className="hero-actions">
          <Link className="primary-link" to={user ? '/dashboard' : '/register'}>
            {user ? 'Open dashboard' : 'Create free account'}
          </Link>
          {!user && <Link className="nav-link" to="/login">I already have an account</Link>}
        </div>

        <div className="status-row">
          <div className="status-card">
            <small>Backend API</small>
            <strong>{apiStatus}</strong>
          </div>
          <div className="status-card">
            <small>MongoDB</small>
            <strong>{dbStatus}</strong>
          </div>
        </div>
      </section>

      <section className="next">
        <p className="eyebrow">YOUR NEXT STEP</p>
        <h2>Prepare with a clear plan.</h2>
        <p>
          Create your account to get started. Topic-wise practice, progress
          tracking, and interview preparation tools will be built into your
          workspace as the platform develops.
        </p>
      </section>

      <footer>Developer Interview Platform · v0.1.0</footer>
    </main>
  );
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/practice" element={<Practice />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
