# -*- coding: utf-8 -*-
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

CLIENT_PATH = Path(__file__).resolve().parents[1] / 'models' / 'farazsms.py'
SPEC = importlib.util.spec_from_file_location('farazsms_client', CLIENT_PATH)
farazsms = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(farazsms)


class DummyResponse(object):
    def __init__(self, status_code, payload, text=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload)

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class TestFarazSmsHelpers(unittest.TestCase):

    def test_headers_use_case_sensitive_api_key(self):
        headers = farazsms.farazsms_headers('secret-key')
        self.assertEqual(headers['Api-Key'], 'secret-key')
        self.assertEqual(headers['Content-Type'], 'application/json')
        self.assertEqual(headers['Accept'], 'application/json')
        self.assertNotIn('apikey', headers)
        self.assertNotIn('Authorization', headers)

    def test_normalize_recipient_formats(self):
        self.assertEqual(farazsms.normalize_recipient('+989120000000'), '09120000000')
        self.assertEqual(farazsms.normalize_recipient('00989120000000'), '09120000000')
        self.assertEqual(farazsms.normalize_recipient('989120000000'), '09120000000')
        self.assertEqual(farazsms.normalize_recipient('9120000000'), '09120000000')
        self.assertEqual(farazsms.normalize_recipient('09120000000'), '09120000000')
        self.assertEqual(farazsms.normalize_recipient(' 0912 000 0000 '), '09120000000')

    def test_success_accepts_http_200_and_201(self):
        payload = {'status': 'success', 'data': 123, 'message': ''}
        self.assertTrue(farazsms.is_send_success(200, payload))
        self.assertTrue(farazsms.is_send_success(201, payload))
        self.assertFalse(farazsms.is_send_success(401, payload))
        self.assertFalse(farazsms.is_send_success(200, {'status': 'error', 'message': 'Unauthorized'}))

    def test_extract_error_message_from_supported_shapes(self):
        self.assertEqual(
            farazsms.extract_error_message({'message': 'Unauthorized'}),
            'Unauthorized',
        )
        self.assertEqual(
            farazsms.extract_error_message({'messages': ['invalid line', 'invalid recipient']}),
            'invalid line, invalid recipient',
        )
        self.assertEqual(
            farazsms.extract_error_message({'messages': {'recipient': ['required']}}),
            'required',
        )


class TestFarazSmsRequests(unittest.TestCase):

    @patch.object(farazsms.requests, 'post')
    def test_send_simple_sms_posts_official_payload(self, mock_post):
        mock_post.return_value = DummyResponse(200, {'status': 'success', 'data': 11, 'message': ''})

        response = farazsms.send_simple_sms(
            api_key='test-key',
            line_number='30001234',
            recipients=['+989120000000'],
            text='hello',
            number_format='english',
        )

        self.assertEqual(response.status_code, 200)
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], 'https://api.iranpayamak.com/ws/v1/sms/simple')
        self.assertEqual(kwargs['headers']['Api-Key'], 'test-key')
        self.assertEqual(kwargs['headers']['Content-Type'], 'application/json')
        self.assertEqual(kwargs['headers']['Accept'], 'application/json')
        self.assertEqual(kwargs['json'], {
            'text': 'hello',
            'recipients': ['09120000000'],
            'line_number': '30001234',
            'number_format': 'english',
        })
        self.assertNotIn('username', kwargs['json'])
        self.assertNotIn('password', kwargs['json'])

    @patch.object(farazsms.requests, 'post')
    def test_send_pattern_sms_posts_official_payload(self, mock_post):
        mock_post.return_value = DummyResponse(201, {'status': 'success', 'data': 22, 'message': ''})

        farazsms.send_pattern_sms(
            api_key='test-key',
            line_number='30001234',
            recipient='09120000000',
            code='PATTERN_CODE',
            attributes={'var1': 'val1'},
            number_format='english',
        )

        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], 'https://api.iranpayamak.com/ws/v1/sms/pattern')
        self.assertEqual(kwargs['json'], {
            'code': 'PATTERN_CODE',
            'recipient': '09120000000',
            'attributes': {'var1': 'val1'},
            'line_number': '30001234',
            'number_format': 'english',
        })

    @patch.object(farazsms.requests, 'get')
    def test_get_account_balance_uses_api_key_header(self, mock_get):
        mock_get.return_value = DummyResponse(200, {
            'status': 'success',
            'message': None,
            'data': {'balanceAmount': 5000, 'balanceCount': 25, 'details': []},
        })

        response = farazsms.get_account_balance('test-key')
        payload = farazsms.parse_response_payload(response)

        args, kwargs = mock_get.call_args
        self.assertEqual(args[0], 'https://api.iranpayamak.com/ws/v1/account/balance')
        self.assertEqual(kwargs['headers']['Api-Key'], 'test-key')
        self.assertEqual(payload['data']['balanceAmount'], 5000)

    @patch.object(farazsms.requests, 'post', side_effect=Exception('network down'))
    def test_request_errors_return_error_payload(self, mock_post):
        response = farazsms.send_simple_sms(
            api_key='test-key',
            line_number='30001234',
            recipients=['09120000000'],
            text='hello',
        )
        payload = farazsms.parse_response_payload(response)
        self.assertEqual(response.status_code, 0)
        self.assertEqual(payload['status'], 'error')
        self.assertIn('network down', payload['message'])
        self.assertFalse(farazsms.is_send_success(response.status_code, payload))


if __name__ == '__main__':
    unittest.main()
