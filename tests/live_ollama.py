"""Run against the started app and local Ollama: python tests/live_ollama.py."""
import requests

BASE = 'http://localhost:8765'


def turn(message, session=None):
    response = requests.post(f'{BASE}/api/chat', json={
        'message': message, 'session_id': session,
    }, timeout=70)
    response.raise_for_status()
    result = response.json()
    print(message, result['stage'], ascii(result['extracted']), result['estimate'], flush=True)
    return result


def run():
    for path in ('/', '/health', '/static/style.css', '/static/chat.js'):
        requests.get(BASE + path, timeout=5).raise_for_status()
    complete = turn('Need a cab from Whitefield to MG Road at 6 pm.')
    assert complete['extracted'] == dict(pickup='Whitefield', drop='MG Road',
                                        time='6 pm', service_type='cab'), complete
    assert complete['stage'] == 'awaiting_confirmation'
    assert complete['estimate'] == dict(distance_km=18, fare_inr=384)
    assert turn('Confirm', complete['session_id'])['stage'] == 'confirmed'

    partial = turn('I need a cab from Whitefield at 7 pm.')
    assert partial['extracted'] == dict(pickup='Whitefield', drop=None,
                                       time='7 pm', service_type='cab'), partial
    assert partial['stage'] == 'collecting'
    finished = turn('MG Road', partial['session_id'])
    assert finished['extracted'] == dict(pickup=None, drop='MG Road',
                                        time=None, service_type=None), finished
    assert finished['details'] == dict(pickup='Whitefield', drop='MG Road',
                                       time='7 pm', service_type='cab')
    assert finished['estimate'] == complete['estimate']
    assert turn('Confirm', finished['session_id'])['stage'] == 'confirmed'
    print('PASS: both live Ollama conversations and startup checks')


if __name__ == '__main__':
    run()
