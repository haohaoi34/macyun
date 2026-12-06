from unittest import TestCase
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from app import epay
# Keep the actual client for these tests. The shared fixture replaces it for checkout tests.
from app.epay import query


class EpayQueryTests(TestCase):
    def test_niman_v1_reads_url_encoded_query_parameters(self):
        paid = {'code': 1, 'status': 1}
        for gateway in ('https://api.niman.cn/', 'https://api.niman.cn/submit.php'):
            with self.subTest(gateway=gateway), patch.object(epay.net, 'fetch_json', return_value=paid) as fetch:
                self.assertEqual(query(gateway, '1001', 'fake+key&value', 'CD123'), paid)
                method, url = fetch.call_args.args
                endpoint = urlsplit(url)
                self.assertEqual(method, 'GET')
                self.assertEqual((endpoint.scheme, endpoint.netloc, endpoint.path), ('https', 'api.niman.cn', '/api.php'))
                self.assertEqual(parse_qs(endpoint.query), {
                    'act': ['order'], 'pid': ['1001'], 'key': ['fake+key&value'], 'out_trade_no': ['CD123'],
                })
                self.assertEqual(fetch.call_args.kwargs, {'require_success': True})

    def test_other_gateway_uses_post_form(self):
        with patch.object(epay.net, 'fetch_json', return_value={'code': -1}) as fetch:
            self.assertIsNone(query('https://pay.example.test/submit.php', '1001', 'fake-key', 'CD123'))
            fetch.assert_called_once_with('POST', 'https://pay.example.test/api.php', require_success=True,
                                          form={'act': 'order', 'pid': '1001', 'key': 'fake-key', 'out_trade_no': 'CD123'})
