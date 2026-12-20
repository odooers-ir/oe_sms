# -*- coding: utf-8 -*-
import json
import logging

import requests

_logger = logging.getLogger(__name__)

FARAZSMS_BASE_URL = 'https://api.iranpayamak.com'
FARAZSMS_SIMPLE_URL = FARAZSMS_BASE_URL + '/ws/v1/sms/simple'
FARAZSMS_PATTERN_URL = FARAZSMS_BASE_URL + '/ws/v1/sms/pattern'
FARAZSMS_BALANCE_URL = FARAZSMS_BASE_URL + '/ws/v1/account/balance'
DEFAULT_NUMBER_FORMAT = 'english'
REQUEST_TIMEOUT = 60


class FarazSmsResponse(object):
    """Lightweight response used when the HTTP request cannot be completed."""

    def __init__(self, status_code, payload, text=''):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text or json.dumps(self._payload)

    def json(self):
        return self._payload


def farazsms_headers(api_key):
    """Return Faraz SMS headers. The Api-Key header name is case-sensitive."""
    return {
        'Api-Key': api_key or '',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }


def normalize_recipient(number):
    """Normalize Iranian mobile numbers to the 09xxxxxxxxx format."""
    if not number:
        return number
    value = str(number).strip().replace(' ', '').replace('-', '')
    if value.startswith('+98'):
        value = '0' + value[3:]
    elif value.startswith('0098'):
        value = '0' + value[4:]
    elif value.startswith('98') and len(value) == 12:
        value = '0' + value[2:]
    elif value.startswith('9') and len(value) == 10:
        value = '0' + value
    return value


def parse_response_payload(response):
    try:
        payload = response.json()
    except Exception:
        payload = {
            'status': 'error',
            'message': getattr(response, 'text', '') or 'Invalid JSON response',
            'data': None,
        }
    if not isinstance(payload, dict):
        payload = {
            'status': 'error',
            'message': str(payload),
            'data': None,
        }
    return payload


def extract_error_message(payload, fallback=''):
    if not isinstance(payload, dict):
        return fallback or str(payload)
    for key in ('message', 'messages'):
        value = payload.get(key)
        if not value:
            continue
        if isinstance(value, str):
            return value
        if isinstance(value, (list, tuple)):
            return ', '.join(str(item) for item in value if item)
        if isinstance(value, dict):
            parts = []
            for item in value.values():
                if isinstance(item, (list, tuple)):
                    parts.extend(str(entry) for entry in item if entry)
                elif item:
                    parts.append(str(item))
            if parts:
                return ', '.join(parts)
    return fallback


def is_send_success(status_code, payload):
    if status_code not in (200, 201):
        return False
    if not isinstance(payload, dict):
        return False
    status = payload.get('status')
    if status and status != 'success':
        return False
    return True


def _request(method, url, api_key, payload=None):
    headers = farazsms_headers(api_key)
    try:
        if method == 'GET':
            return requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
        return requests.post(url, json=payload, headers=headers, timeout=REQUEST_TIMEOUT)
    except Exception as exc:
        _logger.error('Faraz SMS request failed: %s', exc)
        error_payload = {
            'status': 'error',
            'message': str(exc),
            'data': None,
        }
        return FarazSmsResponse(0, error_payload, str(exc))


def send_simple_sms(api_key, line_number, recipients, text, number_format=None):
    if isinstance(recipients, str):
        recipients = [recipients]
    payload = {
        'text': text,
        'recipients': [normalize_recipient(number) for number in recipients],
        'line_number': line_number,
        'number_format': number_format or DEFAULT_NUMBER_FORMAT,
    }
    return _request('POST', FARAZSMS_SIMPLE_URL, api_key, payload)


def send_pattern_sms(api_key, line_number, recipient, code, attributes=None, number_format=None):
    payload = {
        'code': code,
        'recipient': normalize_recipient(recipient),
        'attributes': attributes or {},
        'line_number': line_number,
        'number_format': number_format or DEFAULT_NUMBER_FORMAT,
    }
    return _request('POST', FARAZSMS_PATTERN_URL, api_key, payload)


def get_account_balance(api_key):
    return _request('GET', FARAZSMS_BALANCE_URL, api_key)
