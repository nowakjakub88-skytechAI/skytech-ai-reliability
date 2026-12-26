import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from demo.build import build, HERE


class DemoTests(unittest.TestCase):
    def test_published_results(self):
        self.assertEqual(build(), (HERE / "SKYTECH_Demo_PL.html").read_text(encoding="utf-8"))

    @unittest.skipUnless(os.environ.get("SKYTECH_CHROME") == "1", "opt-in Chrome smoke test")
    def test_browser(self):
        chrome = shutil.which("google-chrome")
        self.assertIsNotNone(chrome)
        probe = """
        <script>
        (() => {
          function check(ok){if(!ok)throw Error('check failed')}
          check(example.options.length===10 && get('reason').textContent==='condition_after');
          for(let mode=0;mode<4;mode++){
            profile.value=mode;profile.onchange();
            get('btn-all').click();
            for(let j=0;j<10;j++){
              example.value=j;example.onchange();
              check(get('reason').textContent===data.cases[j].results[mode][1]);
              check(get('source').textContent===data.cases[j].source);
              check(guide[get('reason').textContent]);
              get('next').click();check(+example.value===(j+1)%10);
            }
          }
          for(const [k,n] of Object.entries({match:3,review:4,missing:3,all:10})){
            get('btn-'+k).click();check(example.options.length===n);
            window.onbeforeprint();check(document.querySelectorAll('article').length===n);
          }
          document.body.dataset.test='passed';
        })()
        </script>"""
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "demo.html"
            page.write_text(build().replace("</body>", probe + "</body>"), encoding="utf-8")
            result = subprocess.run([chrome, "--headless", "--disable-background-networking",
                                     "--user-data-dir=" + tmp + "/profile", "--dump-dom", page.as_uri()],
                                    capture_output=True, timeout=45)
            self.assertIn(b'data-test="passed"', result.stdout, result.stderr[-500:])
