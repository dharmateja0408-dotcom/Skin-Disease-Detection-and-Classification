document.addEventListener('DOMContentLoaded', () => {
  const widget = document.getElementById('chatWidget');
  const body = document.getElementById('chatBody');
  const input = document.getElementById('chatInput');
  const send = document.getElementById('sendBtn');
  const toggle = document.getElementById('chatToggle');
  const close = document.getElementById('closeChat');
  if (!widget || !body || !input || !send || !toggle || !close) return;

  const history = [];
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
  toggle.addEventListener('click', () => widget.classList.add('open'));
  close.addEventListener('click', () => widget.classList.remove('open'));

  function addMessage(text, role) {
    const item = document.createElement('div');
    item.className = `chat-message ${role}`;
    item.textContent = text;
    body.appendChild(item);
    body.scrollTop = body.scrollHeight;
  }

  async function sendMessage() {
    const text = input.value.trim();
    if (!text || send.disabled) return;
    input.value = '';
    addMessage(text, 'user');
    history.push({role: 'user', content: text});
    send.disabled = true;
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf},
        body: JSON.stringify({history})
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Chat request failed.');
      addMessage(result.response, 'assistant');
      history.push({role: 'assistant', content: result.response});
    } catch (error) {
      addMessage(error.message || 'Chat service is unavailable.', 'assistant');
      history.pop();
    } finally {
      send.disabled = false;
      input.focus();
    }
  }

  send.addEventListener('click', sendMessage);
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  });
});
