import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import feed
import profile

DOC = profile.README.read_text()
DEMO = 'test-example-tool'
RAW = (f'---\nname: {DEMO}\ndescription: Review example information to identify missing evidence.\n---\n'
       '# Example tool\n\nUse only synthetic sample data. This is an offline example for tests.').encode()


class ProfileTests(unittest.TestCase):
    def test_safe_add(self):
        item = feed.parse(DEMO, RAW)
        result = profile.append(DOC, [item])
        self.assertEqual(profile.known(result), profile.known(DOC) + [DEMO])
        self.assertEqual(profile.append(result, []), result)
        self.assertEqual(result.split(profile.END)[1], DOC.split(profile.END)[1])
        with self.assertRaises(ValueError):
            profile.append(result, [item])

    def test_block(self):
        item = feed.parse(DEMO, RAW)
        for field, bad in [('url','https://example.invalid'),('name','Bad [click]'),('result','Read example.net today')]:
            with self.assertRaises(ValueError):
                profile.append(DOC, [dict(item, **{field:bad})])
        with self.assertRaises(ValueError):
            profile.append(DOC.replace(profile.END,'missing'), [item])

    def test_site_not_ready(self):
        with patch.object(feed, 'fetch', return_value=b''), patch.object(feed,'cards',return_value=profile.known(DOC)), \
             patch.object(feed,'release',return_value=('a'*40,[feed.parse(DEMO, RAW)])):
            with self.assertRaisesRegex(ValueError, 'not ready'):
                profile.run()
        self.assertEqual(profile.README.read_text(), DOC)


if __name__ == '__main__':
    unittest.main()
