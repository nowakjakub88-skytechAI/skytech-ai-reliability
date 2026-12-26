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
          document.querySelector('details').open=true;
          const enter=(s,q)=>{
            original.value=s;fragment.value=q;get('check').click();
            return output.textContent;
          };
          check(enter('  ','x').startsWith('Uzupełnij'));
          check(enter('Cena 19 zł','Cena 9 zł').startsWith('Brak'));
          check(enter('A','a').startsWith('Brak'));
          check(enter('e'+String.fromCharCode(769)+'   zł','é zł').startsWith('Znaleziono'));
          check(enter('aaa','aa').startsWith('Kilka'));
          check(enter('tylko <img> prywatne','<img>').startsWith('Znaleziono'));
          check(!excerpt.querySelector('img') && excerpt.querySelector('mark').textContent==='<img>');
          window.onbeforeprint();check(!get('printout').textContent.includes('prywatne'));
          fragment.dispatchEvent(new Event('input'));check(!output.textContent&&!excerpt.textContent);
          const flank='x'.repeat(119);
          enter('a😀'+flank+'Q'+flank+'😀b','Q');
          check(excerpt.textContent==='…😀'+flank+'Q'+flank+'😀…');
          excerpt.focus();check(document.activeElement===excerpt);
          check(enter('a'.repeat(50001),'a').startsWith('Przekroczono'));
          check(!excerpt.textContent);
          check(enter('a','a'.repeat(4001)).startsWith('Przekroczono'));
          check(enter('a'.repeat(50000),'a'.repeat(4000)).startsWith('Kilka'));
          let cancelled=false;
          fragment.setSelectionRange(0,0);
          fragment.onpaste({clipboardData:{getData:()=> 'z'},preventDefault:()=>{cancelled=true}});
          check(cancelled&&!excerpt.textContent&&output.textContent.startsWith('Wklejenie'));
          get('load').click();check(original.value===data.cases[+example.value].source);
          get('clear').click();check(!original.value&&!fragment.value&&document.activeElement===original);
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

    def test_business_content(self):
        from demo import business
        self.assertEqual(business.build(), (HERE / "SKYTECH_Biznes_PL.html").read_text(encoding="utf-8"))
        self.assertEqual(len(business.CASES), 3)
        for case in business.CASES:
            self.assertEqual(sorted(v[1] for v in case["variants"]), [False, True])
            for source, send, why, reply in case["variants"]:
                self.assertEqual(source.count(case["quote"]), 1)
                self.assertTrue(why and reply)
                status, reason = business.diagnose(source, case["quote"], document_guard=True,
                                                   review_conditions=True)
                self.assertIn((status, reason), [("match", "literal_match"),
                                                 ("review_context", "condition_after")])

    @unittest.skipUnless(os.environ.get("SKYTECH_CHROME") == "1", "opt-in Chrome smoke test")
    def test_business_flow(self):
        from demo import business
        probe = """
        <script>
        (() => {
          function check(ok){if(!ok)throw Error('check failed')}
          const click=id=>by(id).click();
          const sequence=[3,2,0,1,5,4];
          const expected=[false,true,false,true,true,false];
          function fit(){
            check(document.documentElement.scrollWidth<=window.innerWidth);
          }
          click('help');check(by('info').open && !by('how').hidden);click('confirm');
          click('method');check(by('info').open && !by('about').hidden);click('confirm');
          for(let n=0;n<6;n++){
            check(key()===sequence[n] && by('source').querySelector('mark').textContent===cases[current].quote);
            check(by('feedback').hidden && !by('reply').textContent && by('trace').hidden);
            check(by('photo').src.startsWith('data:image/webp;base64,'));
            fit();
            click('inspect');
            check(!by('trace').hidden && by('trace').textContent && seen.size===n);
            check(!!by('source').querySelector('.condition')===(key()===0));
            check(by('source').textContent===cases[current].variants[variant].source);
            fit();
            click('inspect');check(by('trace').hidden);
            click(expected[n]?'send':'hold');
            check(by('result').textContent.startsWith('Trafna') && by('reply').textContent);
            check(seen.size===n+1 && !by('feedback').hidden);
            fit();click('next');
          }
          check(by('info').open && by('score').textContent.includes('6 z 6'));
          click('cancel');check(seen.size===6);
          click('next');click('confirm');check(seen.size===0 && key()===3);
          click('send');
          check(by('result').textContent.startsWith('Sprawdź') && by('engine').textContent.startsWith('Znaleziono'));
          click('back');check(!by('reply').textContent);
          click('hold');check(seen.size===1 && !seen.get(3));
          by('industries').children[1].click();check(key()===0);
          click('inspect');click('switch');check(key()===1 && by('trace').hidden);
          click('reset');click('cancel');check(seen.size===1);
          click('reset');click('confirm');check(!seen.size && key()===3);
          document.body.dataset.test='passed';
        })()
        </script>"""
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "demo.html"
            page.write_text(business.build().replace("</body>", probe + "</body>"), encoding="utf-8")
            for width in (360, 1366):
                result = subprocess.run([shutil.which("google-chrome"), "--headless",
                                         "--disable-background-networking", f"--window-size={width},850",
                                         "--user-data-dir=" + tmp + "/profile", "--dump-dom", page.as_uri()],
                                        capture_output=True, timeout=45)
                self.assertIn(b'data-test="passed"', result.stdout, result.stderr[-500:])

    def test_online_walkthrough(self):
        from demo import business
        page = business.walkthrough()
        self.assertEqual(page, (HERE / "POKAZ_PL.md").read_text(encoding="utf-8"))
        self.assertEqual(page.count("<details>"), 3)
        self.assertEqual(page.count("</details>"), 3)
        self.assertEqual(page.count("· Popraw szkic"), 3)
        self.assertEqual(page.count("· Można wysłać"), 3)
        for case in business.CASES:
            self.assertIn("## " + case["name"], page)
            for _, _, why, reply in case["variants"]:
                self.assertIn(why, page)
                self.assertIn(reply, page)
