import React, { useState, useEffect, useRef } from 'react';
import './App.css';

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [company, setCompany] = useState('');
  const [numSlides, setNumSlides] = useState('');
  const [setupDone, setSetupDone] = useState(false);
  const [slideTitles, setSlideTitles] = useState([]);
  const [waitingForProceed, setWaitingForProceed] = useState(false);
  const [inEditMode, setInEditMode] = useState(false);

  const messagesEndRef = useRef(null);

  const orchestratorPort = "5000";

  const handleSend = async () => {
    if (!input.trim()) return;
  
    const userInput = input.trim();
    const userMessage = { text: userInput, isUser: true };
    setMessages(prev => [...prev, userMessage]);
    const lower = userInput.toLowerCase();
    setInput('');
  
    // Proceed flow
    if (waitingForProceed && (lower === 'done' || lower === 'y')) {
      setWaitingForProceed(false);
      setInEditMode(false);
  
      const etaMinutes = parseInt(numSlides, 10) * 2 || 2;
      setMessages(prev => [
        ...prev,
        { text: `Generating slides. ETA: ${etaMinutes} minute${etaMinutes !== 1 ? 's' : ''}...`, isUser: false }
      ]);
  
      try {
        const res = await fetch('http://localhost:5000/run');
        const data = await res.json();
  
        if (data.download_url) {
          setMessages(prev => [
            ...prev,
            {
              jsx: (
                <>
                  <a href={data.download_url} target="_blank" rel="noopener noreferrer" style={{ color: '#4ea1f3' }}>
                    Slide Deck
                  </a>{' '}
                   has been generated!
                </>
              ),
              isUser: false
            }
          ]);
        } else {
          throw new Error('No download URL returned.');
        }
      } catch (err) {
        setMessages(prev => [
          ...prev,
          { text: '❌ Failed to generate or retrieve the deck.', isUser: false }
        ]);
      }
  
      return;
    }
  
    // Enter edit mode if user says no
    if (waitingForProceed && (lower === 'edit' || lower === 'n')) {
      setInEditMode(true);
      const slideList = slideTitles.map((s, i) => `${i + 1}. ${s}`).join('\n');
      setMessages(prev => [
        ...prev,
        { text: 'Edit mode enabled. You can now modify the slide titles.', isUser: false },
        { text: `${slideList}`, isUser: false },
        {
          text: `Commands:
  - add [index] [slide name]
  - delete [index]`,
          isUser: false
        }
      ]);
      return;
    }
  
    // If in edit mode, parse command
    if (inEditMode) {
      const tokens = userInput.split(' ');
      const cmd = tokens[0];
      const index = tokens[1];
  
      if (cmd === 'add' && tokens.length >= 3 && !isNaN(index)) {
        const slideName = tokens.slice(2).join(' ');
  
        try {
          const res = await fetch('http://localhost:5000/editslides', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              op: 'add',
              slide_num: index,
              slide_name: slideName
            })
          });
  
          const newSlides = await res.json(); 

          setNumSlides(newSlides.length.toString());
          setSlideTitles(newSlides);
  
          const slideList = newSlides.map((s, i) => `${i + 1}. ${s}`).join('\n');
          setMessages(prev => [
            ...prev,
            { text: `Slide added.\n\nUpdated slide titles:\n\n${slideList}`, isUser: false },
            { text: `Enter another command or type "done" to continue onto generating the slide deck.`, isUser: false }
          ]);
          setWaitingForProceed(true);
        } catch (err) {
          setMessages(prev => [...prev, { text: 'Error updating slides.', isUser: false }]);
        }
        return;
      }
  
      if (cmd === 'delete' && tokens.length === 2 && !isNaN(index)) {
        try {
          const res = await fetch('http://localhost:5000/editslides', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              op: 'delete',
              slide_num: index
            })
          });
  
          const newSlides = await res.json(); 

          setNumSlides(newSlides.length.toString());
          setSlideTitles(newSlides);
  
          const slideList = newSlides.map((s, i) => `${i + 1}. ${s}`).join('\n');
          setMessages(prev => [
            ...prev,
            { text: `Slide deleted.\n\nUpdated slide titles:\n\n${slideList}`, isUser: false },
            { text: `Enter another command or type "done" to continue onto generating the slide deck.`, isUser: false }
          ]);
          setWaitingForProceed(true);
        } catch (err) {
          setMessages(prev => [...prev, { text: 'Error deleting slide.', isUser: false }]);
        }
        return;
      }
  
      // Invalid command
      setMessages(prev => [
        ...prev,
        { text: 'Invalid command. Please use `add [index] [title]` or `delete [index]`.', isUser: false }
      ]);
      return;
    }
  
    // Default fallback
    setMessages(prev => [
      ...prev,
      { text: `Sorry, I didn’t understand that. Type “yes” to proceed.`, isUser: false }
    ]);
  };
  

  const handleInitialSubmit = async (e) => {
    e.preventDefault();
    if (!company.trim() || !numSlides) return;
  
    setSetupDone(true);
  
    setMessages([
      { text: `Preparing IPO deck for "${company}" with ${numSlides} slides...`, isUser: false }
    ]);
  
    try {
      const response = await fetch(`http://localhost:${orchestratorPort}/initialize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ company, num_slides: numSlides })
      });
  
      const data = await response.json();
      const slides = data.slides || [];
  
      setSlideTitles(slides);
      setWaitingForProceed(true);
  
      const slideList = slides.map((s, i) => `${i + 1}. ${s}`).join('\n');
  
      setMessages(prev => [
        ...prev,
        { text: `Here are the proposed slide titles:\n\n${slideList}`, isUser: false },
        { text: `Would you like to make changes to the titles or continue onto generating the deck? (edit/done)`, isUser: false }
      ]);
    } catch (err) {
      setMessages(prev => [
        ...prev,
        { text: "Error reaching Insight Deck during initialization.", isUser: false }
      ]);
    }
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  if (!setupDone) {
    return (
      <div className="setup-screen">
        <form onSubmit={handleInitialSubmit} className="setup-form">
          <h2>Welcome to Insight Deck Sigma</h2>
          <input
            type="text"
            placeholder="Enter company name"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            required
          />
          <input
            type="number"
            placeholder="How many slides?"
            value={numSlides}
            min={1}
            onChange={(e) => setNumSlides(e.target.value)}
            required
          />
          <button type="submit">Start</button>
        </form>
      </div>
    );
  }

  return (
    <div className="app-container">
      <header className="app-header">
        <div className="title">Insight Deck Sigma</div>
        <button className="clear-btn" onClick={() => setMessages([])}>Clear</button>
      </header>

      <main className="chat-panel">
        <div className="chat-body">
          {messages.map((msg, idx) => (
            <div key={idx} className={`bubble ${msg.isUser ? 'user' : 'bot'}`}>
              {msg.jsx ?? msg.text}
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <div className="chat-input">
          <input
            type="text"
            placeholder="Ask for slide-deck..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          />
          <button onClick={handleSend}>Send</button>
        </div>
      </main>
    </div>
  );
}

export default App;