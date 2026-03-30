import { useNavigate } from 'react-router-dom';

export default function HomePage() {
  const navigate = useNavigate();

  return (
    <div className="page" style={{ maxWidth: 600, marginTop: '12vh' }}>
      <div className="text-center mb-24">
        <h1>virtual<span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>scribe</span></h1>
        <p className="subtitle">Voice-powered exams for blind students</p>
      </div>

      <div className="flex flex-col gap-16">
        <div
          className="card card-clickable"
          onClick={() => navigate('/upload')}
          style={{ padding: 32, textAlign: 'center' }}
        >
          <div style={{ fontSize: 40, marginBottom: 12 }}>📄</div>
          <h2 style={{ marginBottom: 8 }}>Upload exam paper</h2>
          <p className="text-muted" style={{ fontSize: 14 }}>
            Upload a PDF question paper. AI will parse it and give you an exam ID to share.
          </p>
        </div>

        <div
          className="card card-clickable"
          onClick={() => navigate('/join')}
          style={{ padding: 32, textAlign: 'center' }}
        >
          <div style={{ fontSize: 40, marginBottom: 12 }}>🎤</div>
          <h2 style={{ marginBottom: 8 }}>Take an exam</h2>
          <p className="text-muted" style={{ fontSize: 14 }}>
            Enter your exam ID and start. The AI scribe will read questions and take your answers.
          </p>
        </div>
      </div>
    </div>
  );
}
