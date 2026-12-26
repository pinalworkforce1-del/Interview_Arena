set -eu
node test-classic.cjs
node --check restored/dist/app.js
node --check restored/dist/classic-progress.js
node --check restored/dist/classic-host.js
python3 - <<'PY'
from pathlib import Path
p=Path('restored/dist/classic-course.html')
s=p.read_text()
assert 'Reset playtest progress' not in s and 'levelup-ia-classic-v1' in s
Path('/tmp/ia-classic-child.js').write_text(s.split('<script>',1)[1].split('</script>',1)[0])
p.write_text(s.replace('</head>', '<meta http-equiv="Content-Security-Policy" content="connect-src \'self\'"></head>'))
p=Path('restored/dist/index.html')
p.write_text(p.read_text().replace('<script src="classic-progress.js">','<script src="smoke-classic.js"></script><script src="classic-progress.js">',1))
PY
node --check /tmp/ia-classic-child.js
cp smoke-classic.js restored/dist/
cd restored/dist
python3 -m http.server 8000 >/tmp/ia-qa-http.log 2>&1 &
SERVER_PID=$!
trap 'kill $SERVER_PID || true' EXIT
sleep 1
CHROME=$(command -v google-chrome || command -v google-chrome-stable || command -v chromium || command -v chromium-browser)
test -n "$CHROME"
"$CHROME" --headless=new --no-sandbox --disable-gpu --autoplay-policy=no-user-gesture-required --virtual-time-budget=25000 --dump-dom http://127.0.0.1:8000/ > /tmp/ia-qa-dom.html
grep -o 'IA_CLASSIC_SMOKE_.*</pre>' /tmp/ia-qa-dom.html | cut -c1-1200 || true
grep -q 'IA_CLASSIC_SMOKE_PASS' /tmp/ia-qa-dom.html
