const messages = document.querySelector('#messages');
const timeline = document.querySelector('#timeline');
const input = document.querySelector('#message');
const typing = document.querySelector('#typing');
const inspector = document.querySelector('#inspector');
const editHint = document.querySelector('#edit-hint');
const copyStatus = document.querySelector('#copy-status');
const clock = new Intl.DateTimeFormat(undefined, {hour: 'numeric', minute: '2-digit'});
const currency = new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR', maximumFractionDigits: 0
});
const inspectorData = {extracted: null, details: null};
const mobile = window.matchMedia('(max-width: 740px)');
let sessionId = null;
let pending = false;
let cardActions = null;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS(svg.namespaceURI, 'use');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('aria-hidden', 'true');
  use.setAttribute('href', '#' + name);
  svg.append(use);
  return svg;
}

function stamp(time) {
  const now = new Date();
  time.dateTime = now.toISOString();
  time.textContent = clock.format(now);
  return time;
}

function addMeta(item) {
  const meta = element('div', 'message-meta');
  meta.append(stamp(element('time')));
  item.append(meta);
  return meta;
}

function bubble(text, type) {
  const item = element('article', 'bubble ' + type);
  item.append(element('p', '', text));
  const meta = addMeta(item);
  messages.append(item);
  return meta;
}

function delivery(meta, state) {
  const label = element('span', 'sr', state);
  const check = state === 'Delivered' ? icon('delivered') : null;
  const mark = check || element('span', '', state === 'Sending' ? '·' : '!');
  mark.setAttribute('aria-hidden', 'true');
  meta.replaceChildren(meta.firstElementChild, mark, label);
}

function field(list, label, value, valueClass) {
  const group = element('div');
  group.append(element('dt', '', label), element('dd', valueClass, value));
  list.append(group);
}

function action(text, className, handler) {
  const button = element('button', className, text);
  button.type = 'button';
  button.addEventListener('click', handler);
  return button;
}

function removeCardActions() {
  const focused = cardActions?.contains(document.activeElement);
  cardActions?.remove();
  cardActions = null;
  if (focused) timeline.focus({preventScroll: true});
}

function bookingCard(result) {
  const confirmed = result.stage === 'confirmed';
  const {details, estimate} = result;
  const card = element('article', 'bubble booking-card' + (confirmed ? ' success' : ''));
  const heading = element('h2', 'card-title');
  heading.append(icon(confirmed ? 'check' : 'car'),
    document.createTextNode(confirmed ? 'Ride simulation confirmed' : 'Review your ride'));
  card.append(heading);

  const route = element('dl', 'route');
  field(route, 'Pickup', details.pickup);
  field(route, 'Destination', details.drop);
  const facts = element('dl', 'ride-facts');
  field(facts, 'Vehicle', details.service_type, 'vehicle');
  field(facts, 'Pickup time', details.time);
  field(facts, 'Est. distance', estimate.distance_km + ' km');
  const fare = element('div', 'fare');
  fare.append(element('span', '', 'Estimated fare'),
    element('strong', '', currency.format(estimate.fare_inr)));
  card.append(route, facts, fare);

  if (!confirmed) {
    cardActions = element('div', 'card-actions');
    cardActions.append(action('Confirm ride', 'confirm', () => send('Confirm')));
    cardActions.append(action('Edit details', 'edit', () => {
      editHint.hidden = false;
      requestScroll();
      input.focus({preventScroll: true});
    }));
    card.append(cardActions);
  }
  card.append(element('p', 'card-note', confirmed
    ? 'No real ride was booked.'
    : 'Demonstration estimate. Confirmation simulates a booking.'));
  addMeta(card);
  messages.append(card);
}

function paintJson(id, value) {
  inspectorData[id] = value;
  const target = document.getElementById(id);
  const json = JSON.stringify(value, null, 2);
  // Tokenize quoted strings first so punctuation in user content remains text.
  const pattern = /"(?:\\.|[^"\\])*"(\s*:)?|\b(?:null|true|false)\b|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
  const fragment = document.createDocumentFragment();
  let previous = 0;
  for (const match of json.matchAll(pattern)) {
    fragment.append(document.createTextNode(json.slice(previous, match.index)));
    const type = match[1] ? 'key' : match[0].startsWith('"') ? 'string' : 'literal';
    fragment.append(element('span', 'json-' + type, match[0]));
    previous = match.index + match[0].length;
  }
  fragment.append(document.createTextNode(json.slice(previous)));
  target.replaceChildren(fragment);
}

function requestScroll() {
  requestAnimationFrame(() => {
    timeline.scrollTop = timeline.scrollHeight;
  });
}

function setPending(value) {
  pending = value;
  typing.hidden = !value;
  document.querySelectorAll('#send, #reset, [data-example], .card-actions button')
    .forEach(button => { button.disabled = value; });
}

async function send(message) {
  if (pending || !message.trim()) return;
  const keepComposerFocus = document.activeElement === input ||
    document.activeElement === document.querySelector('#send');
  const origin = document.activeElement;
  if (origin instanceof HTMLButtonElement && !keepComposerFocus) {
    timeline.focus({preventScroll: true});
  }

  input.value = '';
  editHint.hidden = true;
  const meta = bubble(message, 'user');
  delivery(meta, 'Sending');
  setPending(true);
  requestScroll();

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({session_id: sessionId, message})
    });
    if (!response.ok) throw new Error('Request failed');
    const result = await response.json();
    sessionId = result.session_id;
    delivery(meta, 'Delivered');
    paintJson('extracted', result.extracted);
    paintJson('details', result.details);

    if (result.estimate && ['awaiting_confirmation', 'confirmed'].includes(result.stage)) {
      removeCardActions();
      bookingCard(result);
    } else {
      if (result.stage !== 'awaiting_confirmation') removeCardActions();
      bubble(result.message, 'bot');
    }
  } catch {
    delivery(meta, 'Failed to send');
    bubble('Could not reach the booking app. Try again.', 'bot');
  } finally {
    setPending(false);
    if (keepComposerFocus && document.activeElement === document.body) {
      input.focus({preventScroll: true});
    }
    requestScroll();
  }
}

document.querySelector('#composer-form').addEventListener('submit', event => {
  event.preventDefault();
  send(input.value);
});
document.querySelectorAll('[data-example]').forEach(button => {
  button.addEventListener('click', () => send(button.dataset.example));
});
document.querySelector('#reset').addEventListener('click', () => send('Reset'));
document.querySelectorAll('[data-copy]').forEach(button => {
  button.addEventListener('click', async () => {
    const id = button.dataset.copy;
    try {
      await navigator.clipboard.writeText(JSON.stringify(inspectorData[id], null, 2));
      button.textContent = 'Copied';
      copyStatus.textContent = 'JSON copied to clipboard.';
      clearTimeout(button.copyTimer);
      button.copyTimer = setTimeout(() => { button.textContent = 'Copy'; }, 1600);
    } catch {
      copyStatus.classList.remove('sr');
      copyStatus.classList.add('card-note');
      copyStatus.textContent = 'Clipboard unavailable. Select and copy the JSON manually.';
    }
  });
});

function setInspectorLayout(event) {
  inspector.open = !event.matches;
  requestScroll();
}

mobile.addEventListener('change', setInspectorLayout);
inspector.addEventListener('toggle', requestScroll);
setInspectorLayout(mobile);
stamp(document.querySelector('#welcome-time'));
paintJson('extracted', null);
paintJson('details', {pickup: null, drop: null, time: null, service_type: null});
