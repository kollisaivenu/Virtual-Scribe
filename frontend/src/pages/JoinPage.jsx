import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';

export default function JoinPage() {
  const navigate = useNavigate();
  const [examId, setExamId] = useState('');
  const [studentName, setStudentName] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleJoin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const res = await api.post('/sessions/start', {
        exam_id: examId.trim(),
        student_name: studentName.trim(),
      });
      navigate(`/exam/${res.data.session_id}`, { state: res.data });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to join exam. Check your exam ID.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page" style={{ maxWidth: 480, marginTop: '10vh' }}>
      <button className="btn btn-ghost mb-16" onClick={() => navigate('/')}>
        ← Back
      </button>

      <h1>Take an exam</h1>
      <p className="subtitle">Enter the exam ID from your teacher and your name to begin.</p>

      <div className="card">
        <form onSubmit={handleJoin}>
          <div className="input-group">
            <label>Your name</label>
            <input
              className="input"
              value={studentName}
              onChange={(e) => setStudentName(e.target.value)}
              placeholder="e.g. John"
              required
            />
          </div>

          <div className="input-group">
            <label>Exam ID</label>
            <input
              className="input"
              value={examId}
              onChange={(e) => setExamId(e.target.value)}
              placeholder="Paste the exam ID here"
              required
              style={{ fontFamily: 'var(--font-mono)', fontSize: 14 }}
            />
          </div>

          {error && <p className="error-msg mb-16">{error}</p>}

          <button className="btn btn-primary btn-lg" style={{ width: '100%' }} disabled={loading}>
            {loading ? 'Joining...' : 'Start exam'}
          </button>
        </form>
      </div>
    </div>
  );
}
