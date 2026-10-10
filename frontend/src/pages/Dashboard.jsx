
import { useAuth } from '../context/AuthContext';

export default function Dashboard() {
  const { user, logout } = useAuth();

  function handleLogout() {
    logout();
  }

  return (
    <main className="page dashboard-page">
      <nav className="nav">
        <div className="mark">DI</div>
        <b>DevInterview</b>
        {/* <span className="tag">YOUR WORKSPACE</span> */}
        <button className="secondary-button" onClick={handleLogout}>
          Sign out
        </button>
      </nav>

      <section className="hero">
        <p className="eyebrow">YOUR INTERVIEW PREPARATION SPACE</p>
        <h1>Welcome,<br /><span>{user?.name || 'Developer'}.</span></h1>
        <p className="intro">
          Your workspace is ready. Build your skills through focused practice,
          technical questions, and interview preparation.
        </p>

        <div className="profile-card">
          <p className="eyebrow">ACCOUNT DETAILS</p>
          <div className="profile-row">
            <span>Name</span>
            <strong>{user?.name}</strong>
          </div>
          <div className="profile-row">
            <span>Email</span>
            <strong>{user?.email}</strong>
          </div>
          <div className="profile-row">
            <span>Account</span>
            <strong>Authenticated</strong>
          </div>
        </div>
      </section>

      <section className="next">
        <p className="eyebrow">UP NEXT</p>
        <h2>Your preparation journey starts here.</h2>
        <p>
          The next stage is to load the approved interview syllabus and build
          topic-wise practice sessions, progress tracking, and job-description
          analysis.
        </p>
      </section>

      <footer>Developer Interview Platform · v0.1.0</footer>
    </main>
  );
}
