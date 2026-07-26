import { useState, useRef, useEffect } from 'react';
import { useAppStore } from '../store';
import { askQuery, getEntityLinks } from '../api';

export default function ChatPanel() {
  const { messages, addMessage, isQuerying, setIsQuerying, setGraphData, setSelectedCase } = useAppStore();
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    const query = input.trim();
    if (!query || isQuerying) return;

    setInput('');
    addMessage({ role: 'user', content: query });
    setIsQuerying(true);

    try {
      const response = await askQuery(query);
      addMessage({
        role: 'assistant',
        content: response.answer || 'No results found.',
        data: response,
      });

      // Update graph canvas if graph data returned
      if (response.graph) {
        setGraphData(response.graph);
      }

      // If table data contains case IDs, select first one
      if (response.table_data?.[0]?.CaseMasterID) {
        setSelectedCase(response.table_data[0].CaseMasterID);
      }
    } catch (err: any) {
      addMessage({
        role: 'assistant',
        content: `Error: ${err.message || 'Failed to connect to backend. Is the server running on port 8000?'}`,
      });
    } finally {
      setIsQuerying(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSuggestion = (text: string) => {
    setInput(text);
  };

  const suggestions = [
    'How many cases by district?',
    'Show criminal networks',
    'Top 10 crime types',
    'Most influential accused',
    'Repeat offenders',
    'Monthly crime trend',
  ];

  return (
    <>
      <div className="panel-header">
        <h3><span className="icon">💬</span> Ask PRAJNA</h3>
        <span className="badge badge-blue" style={{ fontSize: '0.65rem' }}>EN / KN</span>
      </div>

      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`chat-message ${msg.role}`}>
            <div dangerouslySetInnerHTML={{ __html: formatMarkdown(msg.content) }} />
            {msg.data?.confidence > 0 && (
              <div className="xai-card" style={{ marginTop: '8px' }}>
                <div className="xai-confidence">
                  <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Confidence</span>
                  <div className="confidence-bar">
                    <div
                      className="confidence-fill"
                      style={{
                        width: `${(msg.data.confidence || 0) * 100}%`,
                        background:
                          msg.data.confidence > 0.7
                            ? 'var(--accent-green)'
                            : msg.data.confidence > 0.4
                              ? 'var(--accent-amber)'
                              : 'var(--accent-red)',
                      }}
                    />
                  </div>
                  <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)' }}>
                    {((msg.data.confidence || 0) * 100).toFixed(0)}%
                  </span>
                </div>
                {msg.data.query_type && (
                  <span className="badge badge-purple" style={{ marginRight: '4px' }}>
                    {msg.data.query_type}
                  </span>
                )}
                {msg.data.evidence?.length > 0 && (
                  <div className="xai-evidence" style={{ marginTop: '6px' }}>
                    {msg.data.evidence.slice(0, 3).map((e: string, j: number) => (
                      <span key={j} className="evidence-tag">{e.substring(0, 60)}</span>
                    ))}
                  </div>
                )}
              </div>
            )}
            {msg.data?.suggestions?.length > 0 && (
              <div className="suggestions" style={{ marginTop: '8px' }}>
                {msg.data.suggestions.map((s: string, j: number) => (
                  <button key={j} className="suggestion-chip" onClick={() => handleSuggestion(s)}>
                    {s}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
        {isQuerying && (
          <div className="chat-message assistant">
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <div className="loading-spinner" />
              <span>Analyzing...</span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Quick suggestions when chat is fresh */}
      {messages.length <= 1 && (
        <div style={{ padding: '0 12px 8px' }}>
          <div className="suggestions">
            {suggestions.map((s, i) => (
              <button key={i} className="suggestion-chip" onClick={() => handleSuggestion(s)}>
                {s}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="chat-input-area">
        <div className="chat-input-wrapper">
          <input
            className="chat-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about cases, networks, hotspots..."
            disabled={isQuerying}
          />
          <button className="chat-send-btn" onClick={handleSend} disabled={isQuerying || !input.trim()}>
            {isQuerying ? '...' : 'Send'}
          </button>
        </div>
      </div>
    </>
  );
}

// Simple markdown formatting
function formatMarkdown(text: string): string {
  return text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/\n/g, '<br/>');
}
