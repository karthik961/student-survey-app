import React from "react";
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from "react-router-dom";
import SurveyForm from "./components/SurveyForm";
import SurveyList from "./components/SurveyList";
import EditSurvey from "./components/EditSurvey";
import ChatAssistant from "./components/ChatAssistant";
import "./App.css";

function Navbar() {
  const location = useLocation();
  const linkClass = (path) =>
    location.pathname === path ? "nav-link active-link" : "nav-link";

  return (
    <header className="app-header">
      <div className="app-header-content">
        <h1 className="app-title">Student Survey Application</h1>
        <nav className="nav-links">
          <Link to="/" className={linkClass("/")}>Home</Link>
          <Link to="/surveys" className={linkClass("/surveys")}>View Surveys</Link>
          <Link to="/assistant" className={linkClass("/assistant")}>
            AI Assistant
          </Link>
        </nav>
      </div>
    </header>
  );
}

function App() {
  return (
    <Router>
      <div className="app-shell">
        <Navbar />
        <main className="page-container">
          <Routes>
            <Route path="/" element={<SurveyForm />} />
            <Route path="/surveys" element={<SurveyList />} />
            <Route path="/edit/:id" element={<EditSurvey />} />
            <Route path="/assistant" element={<ChatAssistant />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
