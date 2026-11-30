const messages = document.querySelector('#messages');
const input = document.querySelector('#message');
const status = document.querySelector('#status');
const confirmButton = document.querySelector('#confirm');
let sessionId = null;
let pending = false;

function bubble(text, type) {
  const item = document.createElement('p');
  item.className = type;
  item.textContent = text;
  messages.append(item);
  messages.scrollTop = messages.scrollHeight;
}

async function send(message) {
  if (pending || !message.trim()) return;
  pending = true;
  input.value = '';
  bubble(message, 'user');
  status.textContent = 'Waiting for reply…';
  document.querySelectorAll('button').forEach(button => button.disabled = true);

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({session_id: sessionId, message})
    });
    if (!response.ok) throw new Error('Request failed');
    const result = await response.json();
    sessionId = result.session_id;
    bubble(result.message, 'bot');
    document.querySelector('#extracted').textContent = JSON.stringify(result.extracted, null, 2);
    document.querySelector('#details').textContent = JSON.stringify(result.details, null, 2);
    confirmButton.hidden = result.stage !== 'awaiting_confirmation';
  } catch {
    bubble('Could not reach the booking app. Try again.', 'bot');
  } finally {
    pending = false;
    status.textContent = '';
    document.querySelectorAll('button').forEach(button => button.disabled = false);
    input.focus();
  }
}

document.querySelector('form').addEventListener('submit', event => {
  event.preventDefault();
  send(input.value);
});
document.querySelectorAll('[data-example]').forEach(button => {
  button.addEventListener('click', () => send(button.dataset.example));
});
document.querySelector('#reset').addEventListener('click', () => send('Reset'));
confirmButton.addEventListener('click', () => send('Confirm'));
