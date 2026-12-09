    
import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowLeft, ArrowRight, BookOpen, CheckCircle2, CircleHelp, RotateCcw } from 'lucide-react';
import api from '../api/client';

const QUESTION_COUNTS = [5, 10, 15, 20, 25, 50];

export default function Practice() {

  const [searchParams] = useSearchParams();
  const requestedRole = searchParams.get('role')?.trim() || '';
  const [overview, setOverview] = useState(null);
  const [availableTopics, setAvailableTopics] = useState([]);
  const [availableCategories, setAvailableCategories] = useState([]);
  const [availableDifficulties, setAvailableDifficulties] = useState([]);
  const [availableSubjects, setAvailableSubjects] = useState([]);
  const [availableCount, setAvailableCount] = useState(0);
  const [availabilityLoading, setAvailabilityLoading] = useState(false);

  const [role, setRole] = useState('');
  const [experience, setExperience] = useState('');
  const [difficulty, setDifficulty] = useState('');
  const [category, setCategory] = useState('');
  const [topic, setTopic] = useState('');
  const [subject, setSubject] = useState('');
  const [scope, setScope] = useState('all_topics');
  const [selectedTopics, setSelectedTopics] = useState([]);
  const [questionCount, setQuestionCount] = useState(10);

  const [questions, setQuestions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [revealed, setRevealed] = useState({});
  const [answerDetails, setAnswerDetails] = useState({});
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState('');
  const [sessionStarted, setSessionStarted] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadOptions() {
      setLoading(true);
      setError('');

      try {
        const [overviewResponse, rolesResponse] =
          await Promise.all([
            api.get('/syllabus/'),
            api.get('/syllabus/roles/'),
          ]);

        if (!active) return;

        setOverview({
          ...overviewResponse.data,
          role_categories: rolesResponse.data.roles || [],
        });

        const roles = rolesResponse.data.roles || [];
        const roleFromUrl = searchParams.get('role')?.trim() || '';

        const matchingRole = roles.find(
          (item) => item.toLowerCase() === roleFromUrl.toLowerCase()
        );

        setRole(matchingRole || roles[0] || '');
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              'Unable to load practice options. Please try again.'
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadOptions();

    return () => {
      active = false;
    };
  }, [searchParams]);

  useEffect(() => {
    if (!role) return;

    let active = true;

    async function loadAvailability() {
      setAvailabilityLoading(true);

      if (subject && scope === 'selected_topics' && selectedTopics.length === 0) {
        setAvailableCount(0);
        setError('');
        setAvailabilityLoading(false);
        return;
      }

      try {
        const params = { role };

        if (subject) {
          params.subject = subject;
          params.scope = scope;
          if (scope === 'selected_topics') params.topics = selectedTopics;
        }
        if (difficulty) params.difficulty = difficulty;

        if (category) params.category = category;

        const response = await api.get('/questions/options/', { params });

        if (!active) return;

        setAvailableCount(response.data.count || 0);
        setAvailableTopics(response.data.topics || []);
        setAvailableCategories(response.data.categories || []);
        setAvailableDifficulties(response.data.difficulties || []);
        setAvailableSubjects(response.data.subjects || []);
      } catch (err) {
        if (active) {
          setAvailableCount(0);
          setAvailableTopics([]);
          setAvailableCategories([]);
          setAvailableDifficulties([]);
          setAvailableSubjects([]);
          setError('Unable to load available questions. Please try again.');
        }
      } finally {
        if (active) setAvailabilityLoading(false);
      }
    }

    loadAvailability();

    return () => {
      active = false;
    };
  }, [role, subject, scope, selectedTopics, difficulty, category]);

  const availableQuestionCounts = useMemo(() => {
    if (availableCount <= 0) return [];

    return [...new Set([
      ...QUESTION_COUNTS.filter((count) => count <= availableCount),
      ...(availableCount < Math.min(...QUESTION_COUNTS) ||
      !QUESTION_COUNTS.includes(availableCount)
        ? [availableCount]
        : []),
    ])].sort((a, b) => a - b);
  }, [availableCount]);

  useEffect(() => {
    if (!availableQuestionCounts.length) return;
    if (!availableQuestionCounts.includes(questionCount)) {
      setQuestionCount(
        availableQuestionCounts.includes(10)
          ? 10
          : availableQuestionCounts[availableQuestionCounts.length - 1]
      );
    }
  }, [availableQuestionCounts, questionCount]);

  const selectedSubject = availableSubjects.find((item) => item.subject === subject);
  const topicOptions = selectedSubject?.topics || [];
  const scopeIncomplete = !subject || (scope === 'selected_topics' && selectedTopics.length === 0);

  async function startPractice(event) {
    event.preventDefault();
    setError('');
    setStarting(true);

    try {
      const params = {
        limit: questionCount,
        offset: 0,
      };

        if (role) {
            params.role = role;
        }

        if (difficulty) {
            params.difficulty = difficulty;
        }

        // SQL is the stored interview category.
        // MCQ is not a valid interview_category value for these questions.
        if (category) {
          params.category = category;
        }

        params.subject = subject;
        params.scope = scope;
        if (scope === 'selected_topics') params.topics = selectedTopics;

      const response = await api.get('/questions/', { params });
      const results = response.data.results || [];

      if (!results.length) {
        setQuestions([]);
        setSessionStarted(false);
        setError(
          'No published questions match these filters. Try another topic, category, or difficulty.'
        );
        return;
      }

      setQuestions(results);
      setCurrentIndex(0);
      setSelectedAnswers({});
      setRevealed({});
      setAnswerDetails({});
      setSessionStarted(true);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Unable to load questions. Check your connection and try again.'
      );
    } finally {
      setStarting(false);
    }
  }

  async function revealAnswer(question) {
    const id = question.question_id;

    if (!id || revealed[id]) return;

    setError('');

    try {
      const response = await api.get(
        `/questions/${encodeURIComponent(id)}/`
      );

      setAnswerDetails((current) => ({
        ...current,
        [id]: response.data,
      }));
      setRevealed((current) => ({ ...current, [id]: true }));
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          'Unable to load the answer. Please try again.'
      );
    }
  }

  function resetSession() {
    setSessionStarted(false);
    setQuestions([]);
    setCurrentIndex(0);
    setSelectedAnswers({});
    setRevealed({});
    setAnswerDetails({});
    setError('');
  }

  const currentQuestion = questions[currentIndex];
  const currentId = currentQuestion?.question_id;
  const currentDetail = answerDetails[currentId];
  const currentOptions = Array.isArray(currentQuestion?.options)
    ? currentQuestion.options
    : [];

  const answeredCount = Object.keys(selectedAnswers).length;

  return (
    <main className="page dashboard-page">
      <nav className="nav">
        <div className="mark">DI</div>
        <b>DevInterview</b>
        <span className="tag">PRACTICE WORKSPACE</span>
        <Link className="nav-link" to="/dashboard">
          Dashboard
        </Link>
      </nav>

      <div className="practice-content">
        <Link className="practice-back" to="/dashboard">
          <ArrowLeft size={16} /> Back to dashboard
        </Link>

        {!sessionStarted ? (
          <>
            <header className="practice-heading">
              <p className="eyebrow">YOUR NEXT INTERVIEW STARTS HERE</p>
              <h1>
                Practice with<br />
                <span>purpose.</span>
              </h1>
              <p className="intro">
                Choose your target role and build a focused practice session
                using questions from the published question bank.
              </p>
            </header>

            {loading ? (
              <p className="state-message">Loading practice options...</p>
            ) : error && !overview ? (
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
              <form className="practice-form" onSubmit={startPractice}>

                <div className="practice-selection-summary">
                  <div>
                    <span className="summary-label">PRACTICE ROLE</span>
                    <strong>{role || 'Choose a role'}</strong>
                  </div>

                  <div>
                    <span className="summary-label">QUESTIONS AVAILABLE</span>
                    <strong>
                      {availabilityLoading
                        ? 'Checking...'
                        : availableCount.toLocaleString()}
                    </strong>
                  </div>
                </div>

                <div className="practice-form-heading">
                  <div className="practice-icon">
                    <BookOpen size={21} />
                  </div>
                  <div>
                    <h2>Configure your session</h2>
                    <p>Choose the areas you want to practise.</p>
                  </div>
                </div>

                <div className="practice-fields">
                  <div className="practice-field">
                    <label htmlFor="practice-role">Target role</label>
                    <select
                      id="practice-role"
                      value={role}
                      onChange={(event) => {
                        setRole(event.target.value);
                        setSubject('');
                        setSelectedTopics([]);
                        setScope('all_topics');
                        setDifficulty('');
                        setCategory('');
                        setQuestionCount(10);
                        setError('');
                      }}
                      required
                    >
                      <option value="">Select a role</option>
                      {(overview?.role_categories || []).map((item) => (
                        <option key={item} value={item}>{item}</option>
                      ))}
                    </select>
                  </div>

                  <div className="practice-field">
                    <label htmlFor="practice-experience">Experience level</label>
                    <select
                      id="practice-experience"
                      value={experience}
                      onChange={(event) => setExperience(event.target.value)}
                    >
                      <option value="">Any experience level</option>
                      {(overview?.experience_levels || []).map((item) => (
                        <option key={item} value={item}>{item}</option>
                      ))}
                    </select>
                    <small>Preparation preference; not yet applied as an API filter.</small>
                  </div>

                  <div className="practice-field">
                    <label htmlFor="practice-difficulty">Difficulty</label>
                    <select
                      id="practice-difficulty"
                      value={difficulty}
                      onChange={(event) => {
                        setDifficulty(event.target.value);
                        setSelectedTopics([]);
                        setError('');
                      }}
                    >
                      <option value="">Any difficulty</option>
                      {availableDifficulties.map((item) => (
                        <option key={item} value={item}>{item}</option>
                      ))}
                    </select>
                  </div>

                  <div className="practice-field">
                    <label htmlFor="practice-category">Interview category</label>
                    <select
                      id="practice-category"
                      value={category}
                      onChange={(event) => {
                        setCategory(event.target.value);
                        setSelectedTopics([]);
                        setError('');
                      }}
                    >
                      <option value="">Any category</option>
                      {availableCategories.map((item) => (
                        <option key={item} value={item}>{item}</option>
                      ))}
                    </select>
                  </div>

                  <div className="practice-field practice-field-wide">
                    <label htmlFor="practice-subject">Subject</label>
                    <select
                      id="practice-subject"
                      value={subject}
                      onChange={(event) => {
                        setSubject(event.target.value);
                        setSelectedTopics([]);
                        setError('');
                      }}
                      required
                    >
                      <option value="">Select a subject</option>
                      {availableSubjects.map((item) => (
                        <option key={item.subject} value={item.subject}>
                          {item.subject} ({item.count})
                        </option>
                      ))}
                    </select>
                  </div>

                  <fieldset className="practice-field practice-field-wide">
                    <legend>Topic scope</legend>
                    <div className="count-options">
                      <button type="button" disabled={!subject} className={`count-option ${scope === 'all_topics' ? 'selected' : ''}`} onClick={() => { setScope('all_topics'); setSelectedTopics([]); setError(''); }} aria-pressed={scope === 'all_topics'}>
                        All Topics in Subject
                      </button>
                      <button type="button" disabled={!subject} className={`count-option ${scope === 'selected_topics' ? 'selected' : ''}`} onClick={() => { setScope('selected_topics'); setError(''); }} aria-pressed={scope === 'selected_topics'}>
                        Select Specific Topics
                      </button>
                    </div>
                  </fieldset>

                  {scope === 'selected_topics' && (
                    <div className="practice-field practice-field-wide">
                      <label htmlFor="practice-topics">Topics</label>
                      <select
                        id="practice-topics"
                        multiple
                        value={selectedTopics}
                        onChange={(event) => setSelectedTopics(Array.from(event.target.selectedOptions, (option) => option.value))}
                        size={Math.min(Math.max(topicOptions.length, 2), 6)}
                      >
                        {topicOptions.map((item) => (
                          <option key={item.topic} value={item.topic}>
                            {item.topic} ({item.count})
                          </option>
                        ))}
                      </select>
                    </div>
                  )}

                  <fieldset className="practice-field practice-field-wide">
                    <legend>How many questions?</legend>
                      <p className="field-hint">
                        Choose a session length. Only available question counts are shown.
                      </p>
                    <div className="count-options">
                      {availableQuestionCounts.map((count) => (
                        <button
                          key={count}
                          type="button"
                          className={`count-option ${
                            questionCount === count ? 'selected' : ''
                          }`}
                          onClick={() => setQuestionCount(count)}
                          aria-pressed={questionCount === count}
                        >
                          {count}
                        </button>
                      ))}
                    </div>
                  </fieldset>
                  <p className="availability-message" aria-live="polite">
                    {availabilityLoading
                      ? 'Checking questions for your selected filters...'
                      : scopeIncomplete
                        ? 'Choose a subject and, for specific-topic practice, at least one topic.'
                        : availableCount === 0
                        ? 'No published questions match these filters. Try another subject, topic, category, or difficulty.'
                        : `${availableCount.toLocaleString()} published questions match your filters.`}
                  </p>
                </div>

                {error && (
                  <div className="error-panel" role="alert">
                    {error}
                  </div>
                )}

                <div className="practice-form-footer">
                  <p>
                    <CircleHelp size={15} />
                    Only published questions are available for practice.
                  </p>
                  <button
                    className="practice-start-button"
                    type="submit"
                    disabled={starting || availabilityLoading || !role || scopeIncomplete || availableCount === 0 || questionCount > availableCount}
                  >
                    {starting ? 'Loading questions...' : 'Start practice'}
                    {!starting && <ArrowRight size={17} />}
                  </button>
                </div>
              </form>
            )}
          </>
        ) : (
          <section className="practice-session">
            <div className="session-topline">
              <div>
                <p className="eyebrow">PRACTICE SESSION</p>
                <h1>{role}</h1>
              </div>
              <button
                className="secondary-button session-reset"
                onClick={resetSession}
              >
                <RotateCcw size={15} /> End session
              </button>
            </div>

            <div className="session-progress">
              <div className="session-progress-label">
                <span>Question {currentIndex + 1} of {questions.length}</span>
                <span>{answeredCount} answered</span>
              </div>
              <div className="session-progress-track">
                <div
                  className="session-progress-fill"
                  style={{
                    width: `${((currentIndex + 1) / questions.length) * 100}%`,
                  }}
                />
              </div>
            </div>

            <article className="question-card">
              <div className="question-meta">
                <span>{currentQuestion.interview_category || category}</span>
                <span>{currentQuestion.difficulty || difficulty}</span>
                {currentQuestion.topic && <span>{currentQuestion.topic}</span>}
              </div>

              <h2>{currentQuestion.question}</h2>

              {currentQuestion.question_type === 'mcq' &&
                currentOptions.length > 0 && (
                  <div className="answer-options">
                    {currentOptions.map((option, index) => {
                      const optionId = option.id || option.label || String(index);
                      const optionText = option.text || option.value || option.label || '';

                      return (
                        <button
                          key={optionId}
                          type="button"
                          className={`answer-option ${
                            selectedAnswers[currentId] === optionId
                              ? 'selected'
                              : ''
                          }`}
                          onClick={() =>
                            setSelectedAnswers((current) => ({
                              ...current,
                              [currentId]: optionId,
                            }))
                          }
                        >
                          <span className="option-letter">{optionId}</span>
                          <span>{optionText}</span>
                        </button>
                      );
                    })}
                  </div>
                )}

              {currentQuestion.question_type !== 'mcq' && (
                <p className="answer-hint">
                  Think through your answer before revealing the suggested
                  answer and explanation.
                </p>
              )}

              {revealed[currentId] && currentDetail && (
                <div className="revealed-answer">
                  <h3>
                    <CheckCircle2 size={18} /> Suggested answer
                  </h3>
                  <p>{currentDetail.answer || 'No answer available.'}</p>

                  {currentDetail.explanation && (
                    <>
                      <h3>Explanation</h3>
                      <p>{currentDetail.explanation}</p>
                    </>
                  )}

                  {Array.isArray(currentDetail.key_points) &&
                    currentDetail.key_points.length > 0 && (
                      <>
                        <h3>Key points</h3>
                        <ul>
                          {currentDetail.key_points.map((point, index) => (
                            <li key={index}>{point}</li>
                          ))}
                        </ul>
                      </>
                    )}
                </div>
              )}

              {error && (
                <div className="error-panel" role="alert">{error}</div>
              )}

              <div className="question-actions">
                <button
                  className="secondary-button"
                  type="button"
                  disabled={currentIndex === 0}
                  onClick={() => setCurrentIndex((index) => index - 1)}
                >
                  <ArrowLeft size={15} /> Previous
                </button>

                {!revealed[currentId] ? (
                  <button
                    className="practice-start-button"
                    type="button"
                    onClick={() => revealAnswer(currentQuestion)}
                  >
                    Reveal answer
                  </button>
                ) : (
                  <button
                    className="practice-start-button"
                    type="button"
                    disabled={currentIndex === questions.length - 1}
                    onClick={() => setCurrentIndex((index) => index + 1)}
                  >
                    Next question <ArrowRight size={15} />
                  </button>
                )}
              </div>
            </article>

            {currentIndex === questions.length - 1 && revealed[currentId] && (
              <div className="session-complete">
                <CheckCircle2 size={20} />
                <div>
                  <strong>You've reached the end of this session.</strong>
                  <p>
                    You answered or reviewed {questions.length} questions.
                    Scoring and saved session history will be added in a later phase.
                  </p>
                </div>
                <button
                  className="secondary-button"
                  onClick={resetSession}
                >
                  New session
                </button>
              </div>
            )}
          </section>
        )}
      </div>

      <footer>Developer Interview Platform · v0.1.0</footer>
    </main>
  );
}
