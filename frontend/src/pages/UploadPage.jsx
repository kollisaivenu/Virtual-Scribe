import { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';

export default function UploadPage() {
  const navigate = useNavigate();
  const fileRef = useRef(null);

  const [title, setTitle] = useState('');
  const [duration, setDuration] = useState(60);
  const [examId, setExamId] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [creating, setCreating] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleCreate = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      const res = await api.post('/exams', { title, duration_minutes: duration });
      setExamId(res.data.id);
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to create exam');
    } finally {
      setCreating(false);
    }
  };

  const handleUpload = async (file) => {
    if (!file || !file.name.toLowerCase().endsWith('.pdf')) {
      alert('Please upload a PDF file');
      return;
    }
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await api.post(`/exams/${examId}/upload-paper`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setQuestions(res.data.questions);
    } catch (err) {
      alert(err.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleUpload(e.dataTransfer.files[0]);
  };

  const copyId = () => {
    navigator.clipboard.writeText(examId);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="page">
      <button className="btn btn-ghost mb-16" onClick={() => navigate('/')}>
        ← Back
      </button>

      <h1>Upload exam paper</h1>
      <p className="subtitle">Create an exam and upload a PDF. Students will use the exam ID to join.</p>

      {/* Step 1: Create exam */}
      {!examId && (
        <div className="card">
          <h3 className="mb-16">Step 1: Exam details</h3>
          <form onSubmit={handleCreate}>
            <div className="input-group">
              <label>Exam title</label>
              <input
                className="input"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Midterm Exam - CS101"
                required
              />
            </div>
            <div className="input-group">
              <label>Duration (minutes)</label>
              <input
                className="input"
                type="number"
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value))}
                min={5}
                max={300}
                required
              />
            </div>
            <button className="btn btn-primary" disabled={creating}>
              {creating ? 'Creating...' : 'Create exam'}
            </button>
          </form>
        </div>
      )}

      {/* Step 2: Upload PDF */}
      {examId && questions.length === 0 && (
        <div className="card">
          <h3 className="mb-16">Step 2: Upload question paper</h3>

          {/* Show exam ID */}
          <div className="flex items-center gap-12 mb-24" style={{
            padding: '12px 16px',
            background: 'var(--accent-glow)',
            borderRadius: 'var(--radius-sm)',
          }}>
            <span className="text-accent" style={{ fontSize: 13, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>
              Exam ID
            </span>
            <code style={{ fontFamily: 'var(--font-mono)', fontSize: 13, color: 'var(--text-primary)', flex: 1 }}>
              {examId}
            </code>
            <button className="btn btn-secondary" style={{ padding: '6px 12px', fontSize: 12 }} onClick={copyId}>
              {copied ? 'Copied!' : 'Copy'}
            </button>
          </div>

          <div
            className={`upload-area ${dragging ? 'dragging' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => fileRef.current?.click()}
          >
            <input
              ref={fileRef}
              type="file"
              accept=".pdf"
              style={{ display: 'none' }}
              onChange={(e) => handleUpload(e.target.files[0])}
            />
            <div className="upload-icon">📄</div>
            {uploading ? (
              <p className="text-accent">Parsing questions with AI... this may take a moment</p>
            ) : (
              <>
                <p style={{ fontSize: 16, fontWeight: 500 }}>Upload question paper (PDF)</p>
                <p className="text-muted" style={{ fontSize: 14, marginTop: 4 }}>
                  Drop a PDF here or click to browse
                </p>
              </>
            )}
          </div>
        </div>
      )}

      {/* Step 3: Review parsed questions */}
      {examId && questions.length > 0 && (
        <>
          {/* Exam ID card */}
          <div className="card mb-24" style={{ textAlign: 'center', padding: 32 }}>
            <p className="text-muted" style={{ fontSize: 14, marginBottom: 8 }}>Share this exam ID with students:</p>
            <div className="flex items-center justify-between gap-12" style={{
              padding: '16px 20px',
              background: 'var(--accent-glow)',
              borderRadius: 'var(--radius-sm)',
              maxWidth: 500,
              margin: '0 auto',
            }}>
              <code style={{ fontFamily: 'var(--font-mono)', fontSize: 15, color: 'var(--accent)', fontWeight: 600 }}>
                {examId}
              </code>
              <button className="btn btn-primary" style={{ padding: '8px 16px', fontSize: 13 }} onClick={copyId}>
                {copied ? 'Copied!' : 'Copy ID'}
              </button>
            </div>
          </div>

          <h2 className="mb-16">Parsed questions ({questions.length})</h2>
          <div className="flex flex-col gap-12">
            {questions.map((q, i) => (
              <div key={i} className="card">
                <div className="flex justify-between items-center mb-16">
                  <div className="flex items-center gap-12">
                    <span className="text-accent" style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                      Q{q.question_number}
                    </span>
                    <span className={`badge badge-${q.type === 'mcq' ? 'published' : 'draft'}`}>
                      {q.type}
                    </span>
                  </div>
                  <span className="text-muted" style={{ fontSize: 13 }}>{q.max_marks} marks</span>
                </div>
                <p style={{ fontSize: 15, lineHeight: 1.7, whiteSpace: 'pre-wrap' }}>{q.body}</p>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
