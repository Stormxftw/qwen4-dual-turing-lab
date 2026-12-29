"""Serve or measure the pinned Arete text baseline on Windows."""

import argparse
import ctypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import threading
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import uuid4


OUTPUTS = Path(__file__).resolve().parent
WORK = OUTPUTS.parent / 'work'
SERVER = WORK / 'runtime' / 'b13743-cuda12.4' / 'llama-server.exe'
MODEL = WORK / 'models' / 'NousResearch_Arete-27B-IQ4_XS.gguf'
MODEL_BYTES = 15236967424
HOST = '127.0.0.1'
PORT = 18987
ALIAS = 'arete-27b-iq4-xs'
DOCKER_IMAGE = 'node:24-bookworm-slim'
HTTP = build_opener(ProxyHandler({}))

PROMPT = '''Implement this function in plain JavaScript for a calendar scheduling tool:

function findFreeSlots(bookings, dayStart, dayEnd, minimumLength)

All values are integer minutes. Each booking is a two-element array [start, end].
Return the free half-open intervals within [dayStart, dayEnd) as arrays of two integers,
in ascending order. Return only nonempty slots whose duration is at least minimumLength.
Bookings may be unsorted, overlap, touch, extend past either boundary, or lie outside
the day. Ignore empty or reversed bookings. Do not mutate the bookings array or its
entries. Return [] if dayEnd <= dayStart. Assume minimumLength is nonnegative.

Return only the function source, without prose, exports, or Markdown fences.'''

TESTS = r'''
import assert from 'node:assert/strict';
const cases = [
    ['empty day', [], 0, 60, 0, [[0, 60]]],
    ['overlaps and touching', [[30, 50], [10, 20], [18, 30], [40, 45]], 0, 60, 0, [[0, 10], [50, 60]]],
    ['clipped ends and short gaps', [[-20, 10], [20, 30], [40, 100]], 0, 60, 11, []],
    ['inclusive minimum', [[20, 30], [0, 10]], 0, 40, 10, [[10, 20], [30, 40]]],
    ['out of range and invalid bookings', [[62, 70], [28, 27], [-5, 0], [12, 12], [30, 40]], 0, 60, 0, [[0, 30], [40, 60]]],
    ['fully booked', [[60, 120], [0, 60]], 10, 100, 0, []],
    ['reversed day', [[0, 60]], 20, 10, 0, []],
    ['duplicates and nested booking', [[30, 50], [10, 40], [10, 40], [20, 30]], 0, 60, 5, [[0, 10], [50, 60]]],
];
let passed = 0;
for (const [name, bookings, start, end, minimum, expected] of cases) {
    for (const booking of bookings) Object.freeze(booking);
    Object.freeze(bookings);
    try {
        assert.deepEqual(findFreeSlots(bookings, start, end, minimum), expected);
        console.log(`PASS ${name}`);
        passed++;
    } catch (error) {
        console.log(`FAIL ${name} ${error.message}`);
    }
}
console.log(`${passed}/${cases.length} passed`);
process.exitCode = passed === cases.length ? 0 : 1;
'''


def command():
    return [str(SERVER), '-m', str(MODEL), '-dev', 'CUDA0,CUDA1', '-sm', 'layer',
            '-ts', '51,49', '-ngl', '99', '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0',
            '-c', '4096', '-b', '128', '-ub', '128', '-t', '6', '-np', '1',
            '--fit', 'off', '--jinja', '--reasoning', 'off', '--alias', ALIAS,
            '--host', HOST, '--port', str(PORT)]


def server_environment():
    env = {key: value for key, value in os.environ.items() if not key.startswith('LLAMA_ARG_')}
    cache = WORK / 'cuda-cache'
    cache.mkdir(exist_ok=True)
    env.update(CUDA_DEVICE_ORDER='PCI_BUS_ID', CUDA_VISIBLE_DEVICES='0,1',
               CUDA_CACHE_PATH=str(cache))
    return env


def api(path, payload=None, timeout=180):
    request = Request(f'http://{HOST}:{PORT}/{path}',
                      None if payload is None else json.dumps(payload).encode(),
                      {'Content-Type': 'application/json'})
    with HTTP.open(request, timeout=timeout) as response:
        return json.load(response)


def gpu_memory():
    fields = ('index', 'name', 'pci.bus_id', 'memory.total', 'memory.used', 'memory.free',
              'utilization.gpu', 'temperature.gpu', 'clocks.sm', 'clocks.mem')
    report = subprocess.check_output(['nvidia-smi', '--query-gpu=' + ','.join(fields),
                                      '--format=csv,noheader,nounits'], text=True, timeout=5)
    return [dict(zip(fields, (value.strip() for value in row.split(','))))
            for row in report.splitlines() if row.strip()]


def host_memory():
    # MEMORYSTATUSEX, whose seven 64-bit fields follow two 32-bit fields.
    buffer = ctypes.create_string_buffer(64)
    ctypes.c_uint32.from_buffer(buffer).value = ctypes.sizeof(buffer)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(buffer):
        raise OSError('GlobalMemoryStatusEx failed')
    fields = (ctypes.c_uint64 * 7).from_buffer(buffer, 8)
    return dict(total_physical_bytes=fields[0], available_physical_bytes=fields[1],
                commit_limit_bytes=fields[2], available_commit_bytes=fields[3])


def sample_memory(path, phase, stop):
    with path.open('w', encoding='utf-8') as stream:
        while not stop.is_set():
            sample = dict(utc=datetime.now(timezone.utc).isoformat(), phase=phase[0])
            try:
                sample.update(gpus=gpu_memory(), host=host_memory())
            except (OSError, subprocess.SubprocessError) as error:
                sample.update(error=str(error))
            stream.write(json.dumps(sample) + '\n')
            stream.flush()
            stop.wait(0.85)


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')


def check_code(source):
    container = 'arete-baseline-' + uuid4().hex[:12]
    args = ['docker', 'run', '--rm', '--name', container, '--pull=never', '--network=none',
            '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
            '--memory=192m', '--pids-limit=48', '--cpus=1', '--user=1000:1000',
            '-i', DOCKER_IMAGE, 'node', '--input-type=module', '-']
    try:
        result = subprocess.run(args, input=source + '\n' + TESTS, text=True,
                                capture_output=True, timeout=25, encoding='utf-8')
    except subprocess.TimeoutExpired:
        subprocess.run(['docker', 'rm', '-f', container], capture_output=True, timeout=10)
        raise RuntimeError('The isolated JavaScript check timed out') from None
    return dict(returncode=result.returncode, output=result.stdout, error=result.stderr)


def wait_ready(server):
    startup_timeout = 360
    deadline = time.monotonic() + startup_timeout
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError(f'llama-server exited with code {server.returncode}. See server.stderr.log.')
        try:
            if api('health', timeout=2).get('status') == 'ok':
                return
        except (URLError, TimeoutError):
            pass
        time.sleep(0.5)
    raise RuntimeError(f'llama-server did not become ready within {startup_timeout} seconds')


def benchmark():
    subprocess.run(['docker', 'image', 'inspect', '--format', '{{.Id}}', DOCKER_IMAGE],
                   check=True, timeout=10)
    folder = OUTPUTS / 'evidence' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    folder.mkdir(parents=True)
    print(f'Evidence: {folder}', flush=True)
    args = command() + ['--log-verbosity', '5']
    payload = dict(model=ALIAS, messages=[dict(role='user', content=PROMPT)],
                   temperature=0, seed=42, max_tokens=768, cache_prompt=False, stream=False,
                   chat_template_kwargs={'enable_thinking': False})
    write_json(folder / 'request.json', payload)
    write_json(folder / 'launch.json', args)
    write_json(folder / 'before.json', dict(gpus=gpu_memory(), host=host_memory()))
    stop = threading.Event()
    phase = ['load']
    sampler = threading.Thread(target=sample_memory, args=(folder / 'memory.jsonl', phase, stop))
    sampler.start()
    results = []

    try:
        started = time.monotonic()
        with (folder / 'server.stdout.log').open('wb') as stdout, (folder / 'server.stderr.log').open('wb') as stderr:
            with subprocess.Popen(args, env=server_environment(), stdout=stdout, stderr=stderr) as server:
                try:
                    wait_ready(server)
                    ready_seconds = time.monotonic() - started
                    write_json(folder / 'props.json', api('props'))
                    write_json(folder / 'ready.json', dict(seconds=ready_seconds, gpus=gpu_memory(), host=host_memory()))
                    for index in range(1, 4):
                        phase[0] = f'coding-{index}'
                        began = time.monotonic()
                        response = api('v1/chat/completions', payload)
                        elapsed = time.monotonic() - began
                        write_json(folder / f'response-{index}.json', response)
                        choice = response['choices'][0]
                        content = choice['message'].get('content') or ''
                        fenced = re.fullmatch(r'\s*```(?:js|javascript)?\s*\n(.*?)\n```\s*', content, re.DOTALL)
                        source = (fenced.group(1) if fenced else content).strip()
                        (folder / f'answer-{index}.js').write_text(source + '\n', encoding='utf-8')
                        results.append(dict(run=index, seconds=elapsed, finish=choice['finish_reason'],
                                            usage=response['usage'], timings=response['timings']))
                        print(json.dumps(results[-1]), flush=True)
                finally:
                    if server.poll() is None:
                        server.terminate()
    finally:
        stop.set()
        sampler.join()

    for result in results:
        source = (folder / f"answer-{result['run']}.js").read_text(encoding='utf-8')
        result['check'] = check_code(source)
        print(result['check']['output'], end='', flush=True)
        if result['check']['error']:
            print(result['check']['error'], flush=True)
        write_json(folder / 'runs.json', results)
    return int(any(item['check']['returncode'] or item['finish'] != 'stop' for item in results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('serve', 'benchmark'))
    args = parser.parse_args()
    if not SERVER.is_file():
        parser.exit(1, f'Missing pinned llama.cpp server: {SERVER}\n')
    if not MODEL.is_file() or MODEL.stat().st_size != MODEL_BYTES:
        parser.exit(1, f'Missing or incomplete Arete GGUF: {MODEL}\n')
    try:
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            probe.bind((HOST, PORT))
        if args.mode == 'serve':
            print(f'Arete at http://{HOST}:{PORT}/v1 · model {ALIAS} · Ctrl+C to stop', flush=True)
            return subprocess.call(command(), env=server_environment())
        return benchmark()
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
