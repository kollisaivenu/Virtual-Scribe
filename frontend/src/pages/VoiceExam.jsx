import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useLocation, useNavigate } from 'react-router-dom';
import { useSpeech } from '../hooks/useSpeech';
import api from '../services/api';

export default function VoiceExam() {
  const { sessionId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();

  const [sessionData, setSessionData] = useState(location.state || null);
  const [started, setStarted] = useState(false);
  const [currentQ, setCurrentQ] = useState(1);
  const [chatLog, setChatLog] = useState([]);
  const [processing, setProcessing] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const { isListening, isSpeaking, transcript, startListening, speak, stopSpeaking } = useSpeech();
  const chatEndRef = useRef(null);
  const prevTranscript = useRef('');
  const processingRef = useRef(false);

  useEffect(() => {
    if (!sessionData) {
      navigate('/join');
    }
  }, [sessionData, navigate]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatLog]);

  // Called on user click — satisfies Chrome's autoplay policy
  const beginExam = () => {
    if (!sessionData) return;
    const q = sessionData.questions[0];
    const welcomeMsg = `Welcome to your exam. There are ${sessionData.total_questions} questions and the exam will now begin. Question 1: ${q.body}`;
    setChatLog([{ role: 'scribe', text: welcomeMsg }]);
    speak(welcomeMsg);
    setStarted(true);
  };

  useEffect(() => {
    if (transcript && transcript !== prevTranscript.current && !isListening) {
      prevTranscript.current = transcript;
      sendToScribe(transcript);
    }
  }, [transcript, isListening]);

  const sendToScribe = useCallback(async (utterance) => {
    if (processingRef.current || !sessionData) return;
    processingRef.current = true;
    setProcessing(true);

    setChatLog((prev) => [...prev, { role: 'student', text: utterance }]);

    try {
      const res = await api.post('/scribe', {
        session_id: sessionId,
        utterance,
      });

      const { response_text, current_question } = res.data;

      if (current_question) setCurrentQ(current_question);

      setChatLog((prev) => [...prev, { role: 'scribe', text: response_text }]);
      speak(response_text);
    } catch (err) {
      const errorMsg = 'Sorry, I had trouble processing that. Please try again.';
      setChatLog((prev) => [...prev, { role: 'scribe', text: errorMsg }]);
      speak(errorMsg);
    } finally {
      processingRef.current = false;
      setProcessing(false);
    }
  }, [sessionData, sessionId, speak]);

  const handleSubmit = async () => {
    if (!confirm('Are you sure you want to submit your exam? This cannot be undone.')) return;

    try {
      await api.post(`/sessions/${sessionId}/submit`);
      setSubmitted(true);
      const msg = 'Your exam has been submitted successfully. You may now close this page.';
      setChatLog((prev) => [...prev, { role: 'scribe', text: msg }]);
      speak(msg);
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to submit');
    }
  };

  const handleVoiceClick = useCallback(() => {
    if (submitted || processingRef.current) return;
    if (isSpeaking) {
      stopSpeaking();
      return;
    }
    if (isListening) return;
    startListening();
  }, [submitted, isSpeaking, isListening, stopSpeaking, startListening]);

  // Global click anywhere on the page triggers mic
  useEffect(() => {
    if (!started || submitted) return;

    const handleGlobalClick = (e) => {
      // Ignore clicks on buttons (prev, next, submit) so they work normally
      if (e.target.closest('button') && !e.target.closest('.voice-btn')) return;
      handleVoiceClick();
    };

    const handleKeyDown = (e) => {
      if (e.code === 'Space' && !e.repeat) {
        e.preventDefault();
        handleVoiceClick();
      }
    };

    document.addEventListener('click', handleGlobalClick);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('click', handleGlobalClick);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [started, submitted, handleVoiceClick]);

  // Global click/spacebar to begin exam on the start screen
  useEffect(() => {
    if (started || !sessionData) return;

    const handleBeginClick = () => beginExam();
    const handleBeginKey = (e) => {
      if (e.code === 'Space' && !e.repeat) {
        e.preventDefault();
        beginExam();
      }
    };

    document.addEventListener('click', handleBeginClick);
    document.addEventListener('keydown', handleBeginKey);
    return () => {
      document.removeEventListener('click', handleBeginClick);
      document.removeEventListener('keydown', handleBeginKey);
    };
  }, [started, sessionData]);

  if (!sessionData) return null;

  // Show "Begin Exam" screen before starting
  if (!started) {
    return (
      <div className="page">
        <div className="voice-container">
          <h1>Ready to begin</h1>
          <p className="voice-status">
            This exam has {sessionData.total_questions} questions.
            Click anywhere or press spacebar to start — the scribe will read the first question aloud.
          </p>
          <button
            className="voice-btn"
            aria-label="Begin exam"
            style={{ fontSize: 24, fontWeight: 600 }}
          >
            ▶
          </button>
          <p className="text-muted" style={{ fontSize: 14 }}>Click anywhere or press spacebar</p>
        </div>
      </div>
    );
  }

  const currentQuestion = sessionData.questions.find((q) => q.question_number === currentQ);

  return (
    <div className="page">
      <div className="flex justify-between items-center mb-24">
        <div className="voice-nav">
          <button
            className="btn btn-secondary"
            disabled={currentQ <= 1 || submitted}
            onClick={() => {
              const newQ = currentQ - 1;
              setCurrentQ(newQ);
              const q = sessionData.questions.find((x) => x.question_number === newQ);
              if (q) {
                const msg = `Question ${newQ}: ${q.body}`;
                setChatLog((prev) => [...prev, { role: 'scribe', text: msg }]);
                speak(msg);
              }
            }}
          >
            ← Prev
          </button>
          <span className="question-indicator">
            Q {currentQ} / {sessionData.total_questions}
          </span>
          <button
            className="btn btn-secondary"
            disabled={currentQ >= sessionData.total_questions || submitted}
            onClick={() => {
              const newQ = currentQ + 1;
              setCurrentQ(newQ);
              const q = sessionData.questions.find((x) => x.question_number === newQ);
              if (q) {
                const msg = `Question ${newQ}: ${q.body}`;
                setChatLog((prev) => [...prev, { role: 'scribe', text: msg }]);
                speak(msg);
              }
            }}
          >
            Next →
          </button>
        </div>
        <button
          className="btn btn-danger"
          disabled={submitted}
          onClick={handleSubmit}
        >
          {submitted ? 'Submitted' : 'Submit exam'}
        </button>
      </div>

      <div className="voice-container">
        {currentQuestion && (
          <div>
            <div className="voice-question-number">Question {currentQ}</div>
            <div className="voice-question">{currentQuestion.body}</div>
            {currentQuestion.max_marks > 0 && (
              <p className="text-muted mt-16" style={{ fontSize: 14 }}>
                {currentQuestion.max_marks} marks · {currentQuestion.type}
              </p>
            )}
          </div>
        )}

        <button
          className={`voice-btn ${isListening ? 'listening' : ''} ${isSpeaking ? 'speaking' : ''}`}
          onClick={handleVoiceClick}
          disabled={processing || submitted}
          aria-label={
            isListening ? 'Listening... speak now' :
            isSpeaking ? 'Click to stop speaking' :
            'Click to speak'
          }
        >
          {isListening ? '⏺' : isSpeaking ? '🔊' : '🎤'}
        </button>

        <div className="voice-status">
          {submitted
            ? 'Exam submitted. You may close this page.'
            : processing
            ? 'Processing...'
            : isListening
            ? 'Listening... speak now'
            : isSpeaking
            ? 'Scribe is speaking... click to stop'
            : 'Click anywhere or press spacebar to speak'}
        </div>

        <div className="chat-log" role="log" aria-label="Conversation with scribe">
          {chatLog.map((msg, i) => (
            <div key={i} className={`chat-msg ${msg.role}`}>
              {msg.text}
            </div>
          ))}
          <div ref={chatEndRef} />
        </div>
      </div>
    </div>
  );
}
