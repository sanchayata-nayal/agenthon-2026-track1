"""Trusted synthetic runtime checks; requires our hardened Docker image.

No real model or public task answers. This tests isolation and the mocked loop.
"""
import json
import os
import tempfile
from pathlib import Path

from agenthon_agent.agent import solve
from agenthon_agent.execution import execute_python

output = Path("/app/output")
with tempfile.TemporaryDirectory(prefix="probe-task-") as scratch:
    task = Path(scratch)
    (task / "instruction.md").write_text("Sum numbers in data.json; output results.json with key total.")
    (task / "data.json").write_text('[2, 3, 5]')
    security = execute_python('''import os, socket
from pathlib import Path
assert 'MODEL_TOKEN' not in os.environ
for name in ['/proc/self/environ', '/opt/agent/src/agenthon_agent/house.py']:
    try:
        Path(name).read_bytes()
    except PermissionError:
        pass
    else:
        raise AssertionError('filesystem confinement failed')
try:
    socket.socket()
except PermissionError:
    pass
else:
    raise AssertionError('network confinement failed')
print('sandbox probe passed')
''', task, output, 10)
    assert security.exit_code == 0, security
    timed = execute_python("while True: pass", task, output, 0.25)
    assert timed.timed_out or timed.exit_code != 0, timed

    class MockHouse:
        requests_used = 0

        def complete(self, messages, timeout_seconds):
            self.requests_used += 1
            return json.dumps({"code": "import json,os\nfrom pathlib import Path\na=json.loads((Path(os.environ['TASK_DIR'])/'data.json').read_text())\n(Path(os.environ['OUTPUT_DIR'])/'results.json').write_text(json.dumps({'total':sum(a)}))\n",
                               "deliverables": ["results.json"]})

    result = solve(task, output, client=MockHouse(), max_requests=1, budget_seconds=30)
    assert result.completed, result
    assert json.loads((output / "results.json").read_text()) == {"total": 10}
    print(json.dumps({"sandbox_probe": "passed", "mocked_solve": "passed", "house_model": "not tested"}))
