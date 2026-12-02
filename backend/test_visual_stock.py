import unittest
from visual_stock import parse, trusted, search
from unittest.mock import patch
def fixture(license='CC BY 4.0'):
    return {'pageid':42,'title':'File:example.jpg','imageinfo':[{'mime':'image/jpeg','size':100,
      'url':'https://upload.wikimedia.org/wikipedia/commons/example.jpg','descriptionurl':'https://commons.wikimedia.org/wiki/File:example.jpg',
      'extmetadata':{'LicenseShortName':{'value':license},'Artist':{'value':'<b>Author</b>'},
      'LicenseUrl':{'value':'https://creativecommons.org/licenses/by/4.0/'}}}]}
class VisualStockTests(unittest.TestCase):
    def test_license_and_author(self):
        self.assertEqual(parse(fixture())['artist'],'Author')
        self.assertIsNone(parse(fixture('CC BY-NC 4.0')))
    def test_host(self):
        self.assertFalse(trusted('https://upload.wikimedia.org.evil.com/a','upload.wikimedia.org'))
        self.assertFalse(trusted('http://upload.wikimedia.org/a','upload.wikimedia.org'))
    def test_search_no_download_url(self):
        with patch('visual_stock.api',return_value=[fixture(),fixture('unknown')]):
            self.assertEqual(len(search('brain')['items']),1)
            self.assertNotIn('downloadUrl',search('brain')['items'][0])
