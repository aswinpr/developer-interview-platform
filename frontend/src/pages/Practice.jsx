    
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, ArrowRight, BookOpen, CheckCircle2, CircleHelp, RotateCcw } from 'lucide-react';
import api from '../api/client';

const QUESTION_COUNTS = [5, 10, 15, 20, 25, 50];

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
      const path = prefix ? `${prefix} / ${key}` : key;

      if (Array.isArray(child) && child.every((item) => typeof item === 'string')) {
        return child.map((item) => ({
          name: item,
          path: `${path} / ${item}`,
        }));
      }

      if (typeof child === 'string') {
        return [{ name: child, path }];
      }

      return flattenTopics(child, path);
    });
  }

  return [];
}

export default function Practice() {
  const [overview, setOverview] = useState(null);
  const [topicsData, setTopicsData] = useState(null);

  const [role, setRole] = useState('');
  const [experience, setExperience] = useState('');
  const [difficulty, setDifficulty] = useState('Beginner');
  const [category, setCategory] = useState('MCQ');
  const [topic, setTopic] = useState('');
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
        const [overviewResponse, rolesResponse, topicsResponse] =
          await Promise.all([
            api.get('/syllabus/'),
            api.get('/syllabus/roles/'),
            api.get('/syllabus/topics/'),
          ]);

        if (!active) return;

        setOverview({
          ...overviewResponse.data,
          role_categories: rolesResponse.data.roles || [],
        });
        setTopicsData(topicsResponse.data);

        const roles = rolesResponse.data.roles || [];
        if (roles.length) setRole(roles[0]);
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
  }, []);

  const topicOptions = useMemo(() => {
    if (!topicsData) return [];

    const core = flattenTopics(topicsData.core_syllabus || {});
    const technology = flattenTopics(topicsData.technology_specific || {});

    const unique = new Map();
    [...core, ...technology].forEach((item) => {
      unique.set(item.path, item);
    });

    return [...unique.values()].sort((a, b) =>
      a.path.localeCompare(b.path)
    );
  }, [topicsData]);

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
        if (category && category !== "MCQ") {
            params.category = category;
        }

        if (topic) {
            params.topic = topic;
        }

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
                      onChange={(event) => setRole(event.target.value)}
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
                      onChange={(event) => setDifficulty(event.target.value)}
                    >
                      {(overview?.difficulty_levels || []).map((item) => (
                        <option key={item} value={item}>{item}</option>
                      ))}
                    </select>
                  </div>

                  <div className="practice-field">
                    <label htmlFor="practice-category">Interview category</label>
                    <select
                      id="practice-category"
                      value={category}
                      onChange={(event) => setCategory(event.target.value)}
                    >
                      {(overview?.interview_categories || []).map((item) => (
                        <option key={item} value={item}>{item}</option>
                      ))}
                    </select>
                  </div>

                  <div className="practice-field practice-field-wide">
                    <label htmlFor="practice-topic">Topic</label>
                    <select
                      id="practice-topic"
                      value={topic}
                      onChange={(event) => setTopic(event.target.value)}
                    >
                      <option value="">All topics</option>
                      {topicOptions.map((item) => (
                        <option key={item.path} value={item.path}>
                          {item.path}
                        </option>
                      ))}
                    </select>
                  </div>

                  <fieldset className="practice-field practice-field-wide">
                    <legend>Number of questions</legend>
                    <div className="count-options">
                      {QUESTION_COUNTS.map((count) => (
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
                    disabled={starting || !role}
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
