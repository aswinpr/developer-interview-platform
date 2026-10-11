
import { useEffect, useMemo, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import api from '../api/client';
import { Link } from 'react-router-dom';

function flattenTopics(value, prefix = '') {
  if (Array.isArray(value)) {
    return value.flatMap((item) =>
      typeof item === 'string'
        ? [{ name: item, path: prefix ? `${prefix} / ${item}` : item }]
        : flattenTopics(item, prefix)
    );
  }

  if (value && typeof value === 'object') {
    return Object.entries(value).flatMap(([key, child]) => {
      const nextPrefix = prefix ? `${prefix} / ${key}` : key;

      if (Array.isArray(child) && child.every((item) => typeof item === 'string')) {
        return child.map((item) => ({
          name: item,
          path: `${nextPrefix} / ${item}`,
        }));
      }

      if (typeof child === 'string') {
        return [{ name: child, path: nextPrefix }];
      }

      return flattenTopics(child, nextPrefix);
    });
  }

  return [];
}

function TopicGroup({ title, topics, search }) {
  const [expanded, setExpanded] = useState(false);

  const filteredTopics = useMemo(() => {
    const query = search.trim().toLowerCase();
    const allTopics = flattenTopics(topics);

    if (!query) return allTopics;

    return allTopics.filter(
      (topic) =>
        topic.name.toLowerCase().includes(query) ||
        topic.path.toLowerCase().includes(query)
    );
  }, [topics, search]);

  if (filteredTopics.length === 0) return null;

  return (
    <section className="syllabus-group">
      <button
        className="syllabus-group-header"
        type="button"
        onClick={() => setExpanded((current) => !current)}
        aria-expanded={expanded}
      >
        <span>
          <strong>{title}</strong>
          <small>
            {filteredTopics.length} topic
            {filteredTopics.length === 1 ? '' : 's'}
          </small>
        </span>
        <span className="expand-icon">{expanded ? '−' : '+'}</span>
      </button>

      {expanded && (
        <div className="topic-list">
          {filteredTopics.map((topic, index) => (
            <div className="topic-item" key={`${topic.path}-${index}`}>
              <span className="topic-dot" />
              <span>{topic.path}</span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export default function Dashboard() {
  const { user, logout } = useAuth();

  const [overview, setOverview] = useState(null);
  const [roles, setRoles] = useState([]);
  const [topics, setTopics] = useState(null);
  const [selectedRole, setSelectedRole] = useState('');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function loadSyllabus() {
      setLoading(true);
      setError('');

      try {
        const [overviewResponse, rolesResponse, topicsResponse] =
          await Promise.all([
            api.get('/syllabus/'),
            api.get('/syllabus/roles/'),
            api.get('/syllabus/topics/'),
          ]);

        if (!active) return;

        setOverview(overviewResponse.data);
        setRoles(rolesResponse.data.roles || []);
        setTopics(topicsResponse.data);
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              'Unable to load the syllabus. Please try again.'
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadSyllabus();

    return () => {
      active = false;
    };
  }, []);

  const coreGroups = topics?.core_syllabus || {};
  const technologyGroups = topics?.technology_specific || {};

  const visibleCoreGroups = useMemo(
    () =>
      Object.entries(coreGroups).filter(([name, value]) => {
        const query = search.trim().toLowerCase();

        return (
          !query ||
          name.toLowerCase().includes(query) ||
          flattenTopics(value).some(
            (topic) =>
              topic.name.toLowerCase().includes(query) ||
              topic.path.toLowerCase().includes(query)
          )
        );
      }),
    [coreGroups, search]
  );

  const visibleTechnologyGroups = useMemo(
    () =>
      Object.entries(technologyGroups).filter(([name, value]) => {
        const query = search.trim().toLowerCase();

        return (
          !query ||
          name.toLowerCase().includes(query) ||
          flattenTopics(value).some(
            (topic) =>
              topic.name.toLowerCase().includes(query) ||
              topic.path.toLowerCase().includes(query)
          )
        );
      }),
    [technologyGroups, search]
  );

  return (
    <main className="page dashboard-page">
      <nav className="nav">
        <div className="mark">DI</div>
        <b>DevInterview</b>
        <span className="tag">YOUR WORKSPACE</span>
        <button className="secondary-button" onClick={logout}>
          Sign out
        </button>
      </nav>

      <section className="dashboard-content">
        <header className="dashboard-welcome">
          <p className="eyebrow">YOUR INTERVIEW PREPARATION SPACE</p>
          <h1>
            Welcome back,<br />
            <span>{user?.name || 'Developer'}.</span>
          </h1>
          <p className="intro">
            Explore the interview syllabus, choose a developer role, and
            discover the subjects and technologies you can practise.
          </p>
        </header>

        <section className="account-summary">
          <div>
            <span className="summary-label">SIGNED IN AS</span>
            <strong>{user?.name}</strong>
          </div>
          <div>
            <span className="summary-label">EMAIL</span>
            <strong>{user?.email}</strong>
          </div>
          <div>
            <span className="summary-label">SYLLABUS STATUS</span>
            <strong>{loading ? 'Loading...' : error ? 'Unavailable' : 'Connected'}</strong>
          </div>
        </section>

        <section className="workspace-section">
          <div className="section-heading">
            <div>
              <p className="eyebrow">STEP 01</p>
              <h2>Choose your target role</h2>
              <p className="section-description">
                Select a role to mark your current preparation goal.
                Role-specific topic filtering will be added when role mappings
                are defined.
              </p>
            </div>
          </div>

          {loading ? (
            <p className="state-message">Loading available roles...</p>
          ) : error ? (
            <div className="error-panel" role="alert">
              <p>{error}</p>
              <button
                className="secondary-button"
                onClick={() => window.location.reload()}
              >
                Retry
              </button>
            </div>
          ) : (
            <div className="role-grid">
              {roles.map((role) => (
                <button
                  type="button"
                  key={role}
                  className={`role-card ${selectedRole === role ? 'selected' : ''}`}
                  onClick={() => setSelectedRole(role)}
                  aria-pressed={selectedRole === role}
                >
                  <span className="role-card-icon">{"</>"}</span>
                  <strong>{role}</strong>
                  <span className="role-card-action">
                    {selectedRole === role ? 'Selected' : 'Select role'}
                  </span>
                </button>
              ))}
            </div>
          )}

          {selectedRole && (
            <p className="selection-note">
              Current goal: <strong>{selectedRole}</strong>. The master syllabus
              below remains unfiltered by role for now.
            </p>
          )}
        </section>

        <section className="workspace-section syllabus-section">
          <div className="section-heading">
            <div>
              <p className="eyebrow">STEP 02</p>
              <h2>Explore the syllabus</h2>
              <p className="section-description">
                Browse core computer science subjects and technology-specific
                topics from your imported master syllabus.
              </p>
            </div>
          </div>

          {!loading && !error && (
            <>
              <div className="syllabus-meta">
                <div>
                  <span className="summary-label">CORE SUBJECTS</span>
                  <strong>{Object.keys(coreGroups).length}</strong>
                </div>
                <div>
                  <span className="summary-label">TECHNOLOGY GROUPS</span>
                  <strong>{Object.keys(technologyGroups).length}</strong>
                </div>
                <div>
                  <span className="summary-label">QUESTION TYPES</span>
                  <strong>{overview?.interview_categories?.length || 0}</strong>
                </div>
              </div>

              <label className="search-label" htmlFor="topic-search">
                Search subjects and topics
              </label>
              <input
                id="topic-search"
                className="topic-search"
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Try React, arrays, SQL, system design..."
              />

              <div className="syllabus-columns">
                <div>
                  <h3 className="syllabus-column-title">Core subjects</h3>
                  {visibleCoreGroups.map(([name, value]) => (
                    <TopicGroup
                      key={name}
                      title={name}
                      topics={value}
                      search={search}
                    />
                  ))}
                </div>

                <div>
                  <h3 className="syllabus-column-title">
                    Technologies and frameworks
                  </h3>
                  {visibleTechnologyGroups.map(([name, value]) => (
                    <TopicGroup
                      key={name}
                      title={name}
                      topics={value}
                      search={search}
                    />
                  ))}
                </div>
              </div>

              {visibleCoreGroups.length === 0 &&
                visibleTechnologyGroups.length === 0 && (
                  <p className="state-message">
                    No subjects or topics match your search.
                  </p>
                )}
            </>
          )}
        </section>

        <section className="workspace-section practice-promo">
          <p className="eyebrow">STEP 03</p>
          <h2>Ready to practise?</h2>
          <p className="section-description">
            Build a focused interview practice session for your target developer role.
            Choose topics, difficulty, and interview question types.
          </p>
          <Link className="primary-link" to="/practice">
            Configure practice session →
          </Link>
        </section>
      </section>

      <footer>Developer Interview Platform · v0.1.0</footer>
    </main>
  );
}
