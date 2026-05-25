import { Navigate, Route, Routes } from 'react-router-dom';
import MarketingLayout from './layouts/MarketingLayout';
import HomePage from './pages/HomePage';
import AboutPage from './pages/AboutPage';
import ResumePage from './pages/ResumePage';
import VoiceAgentsPage from './pages/VoiceAgentsPage';
import ContactPage from './pages/ContactPage';
import CoachPage from './pages/CoachPage';

function App() {
  return (
    <Routes>
      <Route element={<MarketingLayout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/resume" element={<ResumePage />} />
        <Route path="/voice-agents" element={<VoiceAgentsPage />} />
        <Route path="/contact" element={<ContactPage />} />
      </Route>
      <Route path="/coach" element={<CoachPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
