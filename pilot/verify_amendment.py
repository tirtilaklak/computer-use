"""Public packet check. Only the consent and return procedure should change."""
import json
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_page import verify, require


def get(path):
    return subprocess.check_output(['curl', '-qfsSL', '--max-time', '40',
                                    '-H', 'Accept: text/html',
                                    'https://sciencetostartup.com/research/tools/' + path])


def compare(old, new):
    verify(old)
    def packet(data):
        return json.loads(re.search(rb'^const packet=(.+);$', data, re.M).group(1))
    first, second = packet(old), packet(new)
    require(second.pop('version') == 'CU-inventory-1.1', 'Wrong amendment')
    first.pop('version')
    require(first == second, 'Lists or order changed')
    def timing(data):
        return data[data.index(b'const get=id=>'):data.index(b'function finish(text)')]
    require(timing(old) == timing(new), 'Assignment, options or timing changed')
    require(b'Contribute my answers' in new and b'Keep private' in new and
            b'mailto:' not in new, 'Unexpected sharing controls')


if __name__ == '__main__':
    compare(get('computer-use/pilot/'), get('participate/browser/'))
    print('Both versions give the same tasks, order, random assignment and timing.')
