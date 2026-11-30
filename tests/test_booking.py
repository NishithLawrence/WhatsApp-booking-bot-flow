from unittest.mock import Mock

import pytest
import requests
from fastapi.testclient import TestClient
from pydantic import ValidationError

from booking import extraction, main
from booking.extraction import Details

client = TestClient(main.app)


def turn(message, previous=None):
    response = client.post('/api/chat', json={
        'message': message, 'session_id': previous['session_id'] if previous else None,
    })
    assert response.status_code == 200
    return response.json()


def updates(monkeypatch, *values):
    model = Mock(side_effect=[Details(**value) for value in values])
    monkeypatch.setattr(main, 'extract', model)
    return model


def test_structured_extraction(monkeypatch):
    response = Mock()
    response.json.return_value = {'message': {'content':
        '{"pickup":" Whitefield ","drop":null,"time":null,"service_type":"Taxi"}'}}
    post = Mock(return_value=response)
    monkeypatch.setattr(extraction.requests, 'post', post)
    assert extraction.extract('Taxi from Whitefield', None).model_dump() == {
        'pickup': 'Whitefield', 'drop': None, 'time': None, 'service_type': 'cab',
    }
    assert set(post.call_args.kwargs['json']['format']['required']) == set(Details.model_fields)
    assert extraction.extract('MG Road', 'drop').service_type is None


@pytest.mark.parametrize('payload', [{'pickup': 42}, {'service_type': 'jet'}, {'fare': 1}])
def test_validation_rejects_invalid_fields(payload):
    with pytest.raises(ValidationError):
        Details.model_validate(payload)


def test_missing_merge_confirm_and_reset(monkeypatch):
    model = updates(monkeypatch,
                    dict(pickup='Whitefield', time='7 pm', service_type='cab'),
                    dict(drop='MG Road'))
    partial = turn('I need a cab from Whitefield at 7 pm')
    assert partial['stage'] == 'collecting'
    assert 'going' in partial['message']
    assert turn('confirm', partial)['stage'] == 'collecting'
    review = turn('MG Road', partial)
    model.assert_called_with('MG Road', 'drop')
    assert review['extracted']['pickup'] is None
    assert review['details'] == dict(pickup='Whitefield', drop='MG Road',
                                     time='7 pm', service_type='cab')
    assert review['estimate'] == dict(distance_km=18, fare_inr=384)
    assert review['stage'] == 'awaiting_confirmation'
    confirmed = turn('Confirm', review)
    assert confirmed['stage'] == 'confirmed'
    assert 'No real ride was booked' in confirmed['message']
    assert turn('Confirm', confirmed)['stage'] == 'confirmed'
    assert all(value is None for value in turn('Reset', confirmed)['details'].values())


def test_unsupported_route_and_correction(monkeypatch):
    updates(monkeypatch, dict(pickup='Whitefield', drop='Airport', time='6 pm', service_type='auto'),
            dict(drop='M.G. Road'), dict(pickup='Indiranagar'))
    unsupported = turn('Whitefield to airport at 6 pm by auto')
    assert unsupported['stage'] == 'unsupported_route'
    assert unsupported['estimate'] is None
    assert turn('Confirm', unsupported)['stage'] == 'unsupported_route'
    supported = turn('Change drop to M.G. Road', unsupported)
    assert supported['estimate'] == dict(distance_km=18, fare_inr=269)
    corrected = turn('Change pickup to Indiranagar', supported)
    assert corrected['stage'] == 'awaiting_confirmation'
    assert corrected['estimate'] == dict(distance_km=5, fare_inr=100)


def test_llm_failure_preserves_state(monkeypatch):
    updates(monkeypatch, dict(pickup='Whitefield'))
    partial = turn('From Whitefield')
    monkeypatch.setattr(main, 'extract', Mock(side_effect=requests.Timeout))
    failed = turn('MG Road', partial)
    assert failed['details'] == partial['details']
    assert 'retry' in failed['message']
