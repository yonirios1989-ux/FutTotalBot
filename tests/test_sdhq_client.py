import unittest
from unittest.mock import patch, MagicMock
from sdhq_client import request, ProviderError

class ClientTest(unittest.TestCase):
    @patch.dict("os.environ",{"SDHQ_API_KEY":"test-only"})
    @patch("sdhq_client.urllib.request.urlopen")
    def test_response(self, open_url):
        response=MagicMock()
        response.read.return_value=b'{"data":[{"id":1}]}'
        response.headers={"x-credits-used":"2"}
        open_url.return_value.__enter__.return_value=response
        self.assertEqual(request("nba","get_standings")["data"],[{"id":1}])
        self.assertEqual(open_url.call_args.args[0].get_header("X-api-key"),"test-only")
    @patch.dict("os.environ",{"SDHQ_API_KEY":""})
    def test_missing_key(self):
        with self.assertRaises(ProviderError): request("soccer","get_standings")
    def test_invalid_endpoint(self):
        with self.assertRaises(ValueError): request("nba","../secret")
