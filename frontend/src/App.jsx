import { Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import HomePage from './pages/HomePage';
import UploadPage from './pages/UploadPage';
import JoinPage from './pages/JoinPage';
import VoiceExam from './pages/VoiceExam';

export default function App() {
  return (
    <div className="app">
      <Navbar />
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/upload" element={<UploadPage />} />
        <Route path="/join" element={<JoinPage />} />
        <Route path="/exam/:sessionId" element={<VoiceExam />} />
      </Routes>
    </div>
  );
}
