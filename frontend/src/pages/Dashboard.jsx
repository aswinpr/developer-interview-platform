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

function TopicGroup({ title, topics, search, availableTopicSet, topicCounts }) {
  const [expanded, setExpanded] = useState(false);

  const filteredTopics = useMemo(() => {
    const query = search.trim().toLowerCase();
    return flattenTopics(topics, title).filter((topic) => {
      if (!availableTopicSet.has(topic.path)) return false;
      if (!query) return true;
      return (
        topic.name.toLowerCase().includes(query) ||
        topic.path.toLowerCase().includes(query)
      );
    });
  }, [topics, search, availableTopicSet]);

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
            {filteredTopics.length} topic{filteredTopics.length === 1 ? '' : 's'}
          </small>
        </span>
        <span className="expand-icon">{expanded ? '−' : '+'}</span>
      </button>

      {expanded && (
        <div className="topic-list">
          {filteredTopics.map((topic) => (
            <div className="topic-item" key={topic.path}>
              <span className="topic-dot" />
              <span>{topic.path}</span>
              <strong className="topic-question-count">
                {topicCounts[topic.path] ?? 0} questions
              </strong>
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
  const [availabilityLoading, setAvailabilityLoading] = useState(false);
  const [error, setError] = useState('');
  const [availabilityError, setAvailabilityError] = useState('');
  const [availableTopics, setAvailableTopics] = useState([]);
  const [availableCount, setAvailableCount] = useState(0);
  const [topicCounts, setTopicCounts] = useState({});

  useEffect(() => {
    let active = true;

    async function loadSyllabus() {
      setLoading(true);
      setError('');

      try {
        const [overviewResponse, rolesResponse, topicsResponse] = await Promise.all([
          api.get('/syllabus/'),
          api.get('/syllabus/roles/'),
          api.get('/syllabus/topics/'),
        ]);

        if (!active) return;

        const loadedRoles = rolesResponse.data.roles || [];
        setOverview(overviewResponse.data);
        setRoles(loadedRoles);
        setTopics(topicsResponse.data);
        if (loadedRoles.length) setSelectedRole(loadedRoles[0]);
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

  useEffect(() => {
    if (!selectedRole) return undefined;

    let active = true;

    async function loadRoleAvailability() {
      setAvailabilityLoading(true);
      setAvailabilityError('');
      setSearch('');

      try {
        const response = await api.get('/questions/options/', {
          params: { role: selectedRole },
        });

        if (!active) return;

        setAvailableTopics(response.data.topics || []);
        setAvailableCount(response.data.count || 0);

        const counts = {};
        (response.data.topic_counts || []).forEach((item) => {
          if (item.topic) counts[item.topic] = item.count;
        });
        setTopicCounts(counts);
      } catch (err) {
        if (!active) return;
        setAvailableTopics([]);
        setAvailableCount(0);
        setTopicCounts({});
        setAvailabilityError(
          err.response?.data?.detail ||
            'Unable to load published questions for this role.'
        );
      } finally {
        if (active) setAvailabilityLoading(false);
      }
    }

    loadRoleAvailability();
    return () => {
      active = false;
    };
  }, [selectedRole]);

  const coreGroups = topics?.core_syllabus || {};
  const technologyGroups = topics?.technology_specific || {};
  const availableTopicSet = useMemo(() => new Set(availableTopics), [availableTopics]);

  const visibleCoreGroups = useMemo(() => {
    const query = search.trim().toLowerCase();
    return Object.entries(coreGroups).filter(([name, value]) => {
      const roleTopics = flattenTopics(value, name).filter((topic) => availableTopicSet.has(topic.path));
      return roleTopics.length > 0 && (
        !query || name.toLowerCase().includes(query) || roleTopics.some((topic) =>
          topic.name.toLowerCase().includes(query) || topic.path.toLowerCase().includes(query)
        )
      );
    });
  }, [coreGroups, search, availableTopicSet]);

  const visibleTechnologyGroups = useMemo(() => {
    const query = search.trim().toLowerCase();
    return Object.entries(technologyGroups).filter(([name, value]) => {
      const roleTopics = flattenTopics(value, name).filter((topic) => availableTopicSet.has(topic.path));
      return roleTopics.length > 0 && (
        !query || name.toLowerCase().includes(query) || roleTopics.some((topic) =>
          topic.name.toLowerCase().includes(query) || topic.path.toLowerCase().includes(query)
        )
      );
    });
  }, [technologyGroups, search, availableTopicSet]);

  const visibleTopicGroupCount = visibleCoreGroups.length + visibleTechnologyGroups.length;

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
            Explore the syllabus, choose your target role, and discover the published
            questions available for your preparation.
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
                Select a role to show only syllabus topics with published questions for that role.
              </p>
            </div>
          </div>

          {loading ? (
            <p className="state-message">Loading available roles...</p>
          ) : error ? (
            <div className="error-panel" role="alert">
              <p>{error}</p>
              <button className="secondary-button" onClick={() => window.location.reload()}>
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
                  <span className="role-card-icon">{'</>'}</span>
                  <strong>{role}</strong>
                  <span className="role-card-action">
                    {selectedRole === role ? 'Selected' : 'Select role'}
                  </span>
                </button>
              ))}
            </div>
          )}

          {selectedRole && !loading && !error && (
            <div className="selection-note">
              Current goal: <strong>{selectedRole}</strong>
              {availabilityLoading ? (
                <span> · Checking published questions...</span>
              ) : (
                <span>
                  {' · '}{availableCount.toLocaleString()} published question
                  {availableCount === 1 ? '' : 's'} available
                </span>
              )}
            </div>
          )}
        </section>

        <section className="workspace-section syllabus-section">
          <div className="section-heading">
            <div>
              <p className="eyebrow">STEP 02</p>
              <h2>Explore your role-specific syllabus</h2>
              <p className="section-description">
                Only topics with published questions for the selected role are shown.
              </p>
            </div>
          </div>

          {!loading && !error && (
            <>
              <div className="syllabus-meta">
                <div>
                  <span className="summary-label">AVAILABLE TOPICS</span>
                  <strong>{availableTopics.length}</strong>
                </div>
                <div>
                  <span className="summary-label">PUBLISHED QUESTIONS</span>
                  <strong>{availableCount.toLocaleString()}</strong>
                </div>
                <div>
                  <span className="summary-label">QUESTION TYPES</span>
                  <strong>{overview?.interview_categories?.length || 0}</strong>
                </div>
              </div>

              {availabilityError && (
                <div className="error-panel" role="alert">{availabilityError}</div>
              )}

              <label className="search-label" htmlFor="topic-search">
                Search available subjects and topics
              </label>
              <input
                id="topic-search"
                className="topic-search"
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Try React, arrays, SQL, system design..."
                disabled={availabilityLoading || availableTopics.length === 0}
              />

              {availabilityLoading ? (
                <p className="state-message">Loading topics for {selectedRole}...</p>
              ) : availableTopics.length === 0 ? (
                <p className="state-message">
                  {availabilityError || `No published questions are currently available for ${selectedRole}.`}
                </p>
              ) : (
                <div className="syllabus-columns">
                  <div>
                    <h3 className="syllabus-column-title">Core subjects</h3>
                    {visibleCoreGroups.map(([name, value]) => (
                      <TopicGroup
                        key={name}
                        title={name}
                        topics={value}
                        search={search}
                        availableTopicSet={availableTopicSet}
                        topicCounts={topicCounts}
                      />
                    ))}
                  </div>

                  <div>
                    <h3 className="syllabus-column-title">Technologies and frameworks</h3>
                    {visibleTechnologyGroups.map(([name, value]) => (
                      <TopicGroup
                        key={name}
                        title={name}
                        topics={value}
                        search={search}
                        availableTopicSet={availableTopicSet}
                        topicCounts={topicCounts}
                      />
                    ))}
                  </div>
                </div>
              )}

              {!availabilityLoading && availableTopics.length > 0 && visibleTopicGroupCount === 0 && (
                <p className="state-message">
                  No syllabus topics match your search. Try a different search term.
                </p>
              )}
            </>
          )}
        </section>

        <section className="workspace-section practice-promo">
          <p className="eyebrow">STEP 03</p>
          <h2>Ready to practise?</h2>
          <p className="section-description">
            Build a focused interview practice session for your selected role. Choose topics,
            difficulty, and interview question types.
          </p>
          <Link
            className="primary-link"
            to={`/practice?role=${encodeURIComponent(selectedRole)}`}
          >
            Configure practice session →
          </Link>
        </section>
      </section>

      <footer>Developer Interview Platform · v0.1.0</footer>
    </main>
  );
}
