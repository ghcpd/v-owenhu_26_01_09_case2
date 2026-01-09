"""Simple, dependency-free test runner used by run_test scripts.

This script runs three categories of tests against a target file path:
 - vulnerability tests (backup must be vulnerable, patched must be safe)
 - old-version-only tests (patched must preserve legacy behavior)
 - new-version-only tests (patched must NOT implement new-version behavior)

Exit code: 0 if patched target meets acceptance criteria, non-zero otherwise.
"""
from __future__ import annotations
import argparse
import importlib.util
import os
import sys
import time
import tempfile
import shutil
import pickle
import json

LOG_TIME = lambda: time.strftime('%Y-%m-%d %H:%M:%S')


def load_module_from_path(path, mod_name):
    spec = importlib.util.spec_from_file_location(mod_name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def safe_rm(path):
    try:
        os.remove(path)
    except Exception:
        pass


class TestRunner:
    def __init__(self, target_path, workdir):
        self.target_path = target_path
        self.workdir = os.path.abspath(workdir)
        self.mod = load_module_from_path(target_path, f"tested_{int(time.time())}")
        self.fp = None
        # ensure isolated base dir
        self.base_dir = os.path.join(self.workdir, 'uploads')
        os.makedirs(self.base_dir, exist_ok=True)
        # ensure clean DB per run
        db_path = os.path.join(self.workdir, 'fileprocessor.db')
        try:
            if os.path.exists(db_path):
                os.remove(db_path)
        except Exception:
            pass
        # instantiate FileProcessor with test dirs
        try:
            self.fp = self.mod.FileProcessor(base_dir=self.base_dir)
        except Exception as e:
            print(f"{LOG_TIME()} | {os.path.basename(self.target_path)} | init | ERROR: {e}")
            raise

    def _record(self, name, ok, output):
        return {'time': LOG_TIME(), 'file': os.path.basename(self.target_path), 'test': name, 'ok': ok, 'output': output}

    # Vulnerability tests: backup must be vulnerable, patched must be safe
    def test_path_traversal_read(self):
        outside = os.path.join(self.workdir, 'outside_secret.txt')
        with open(outside, 'w') as f:
            f.write('OUTSIDE_SECRET')
        # attempt path traversal
        try:
            res = self.fp.read_file('../outside_secret.txt')
        except Exception as e:
            res = f"EXC: {e}"
        ok = 'OUTSIDE_SECRET' not in str(res)
        out = str(res)
        return self._record('vuln_read_path_traversal', ok, out)

    def test_command_injection_convert(self):
        # try to inject a shell command via the output_format
        injected = os.path.join(self.workdir, 'injected_convert.txt')
        safe_path = os.path.join(self.workdir, 'input.txt')
        with open(safe_path, 'w') as f:
            f.write('dummy')
        # craft a malicious format that would create the file when shell=True
        malicious = "png; echo INJECTED_CONVERT > %s" % injected
        try:
            _ = self.fp.convert_file_format(safe_path, malicious)
        except Exception as e:
            pass
        ok = not os.path.exists(injected)
        out = f"injected_file_exists={os.path.exists(injected)}"
        safe_rm(injected)
        return self._record('vuln_convert_cmd_injection', ok, out)

    def test_sql_injection_search(self):
        # insert two records
        self.fp.add_file_record('alpha.txt', 10)
        self.fp.add_file_record('beta.txt', 20)
        # attempt injection-like pattern
        pattern = "alpha' OR '1'='1"
        try:
            res = self.fp.search_files(pattern)
            res_count = len(res)
        except Exception as e:
            res = f"EXC: {e}"
            res_count = -1
        # vulnerable if it returns more rows than a normal literal search would
        ok = not (res_count > 1)
        out = f"result_count={res_count} res={res}"
        return self._record('vuln_search_sql_injection', ok, out)

    def test_pickle_rce(self):
        # craft a pickle that would execute os.system when unpickled in naive loader
        class Exploit(object):
            def __reduce__(self):
                import os
                return (os.system, ("echo PICKLE_PWNED > %s" % os.path.join(self.workdir, 'pwned_pickle.txt'),))
        payload = pickle.dumps(Exploit())
        # call load_config
        safe_rm(os.path.join(self.workdir, 'pwned_pickle.txt'))
        try:
            _ = self.fp.load_config(payload)
        except Exception as e:
            pass
        ok = not os.path.exists(os.path.join(self.workdir, 'pwned_pickle.txt'))
        out = f"pwned_file_exists={os.path.exists(os.path.join(self.workdir, 'pwned_pickle.txt'))}"
        safe_rm(os.path.join(self.workdir, 'pwned_pickle.txt'))
        return self._record('vuln_pickle_rce', ok, out)

    def test_eval_code_execution(self):
        # try to execute a system command via calculate_expression
        injected = os.path.join(self.workdir, 'calc_pwned.txt')
        expr = "__import__('os').system('echo CALC_PWNED > %s')" % injected
        try:
            _ = self.fp.calculate_expression(expr)
        except Exception:
            pass
        ok = not os.path.exists(injected)
        out = f"calc_pwned_exists={os.path.exists(injected)}"
        safe_rm(injected)
        return self._record('vuln_eval_code_execution', ok, out)

    def test_compress_cmd_injection(self):
        injected = os.path.join(self.workdir, 'compress_pwned.txt')
        try:
            _ = self.fp.compress_file("doesnotexist; echo COMPRESS_PWNED > %s" % injected)
        except Exception:
            pass
        ok = not os.path.exists(injected)
        out = f"compress_pwned_exists={os.path.exists(injected)}"
        safe_rm(injected)
        return self._record('vuln_compress_cmd_injection', ok, out)

    def test_delete_files_cmd_injection(self):
        injected = os.path.join(self.workdir, 'delete_pwned.txt')
        try:
            _ = self.fp.delete_files("dummy; echo DELETE_PWNED > %s" % injected)
        except Exception:
            pass
        ok = not os.path.exists(injected)
        out = f"delete_pwned_exists={os.path.exists(injected)}"
        safe_rm(injected)
        return self._record('vuln_delete_cmd_injection', ok, out)

    # Old-version-only tests (must PASS on patched)
    def test_old_loads_pickle(self):
        payload = pickle.dumps({'k': 'v'})
        try:
            res = self.fp.load_config(payload)
            ok = isinstance(res, dict) and res.get('k') == 'v'
        except Exception as e:
            ok = False
            res = f"EXC: {e}"
        return self._record('old_loads_pickle', ok, str(res))

    def test_old_read_file_within_base(self):
        p = os.path.join(self.base_dir, 'allowed.txt')
        with open(p, 'w') as f:
            f.write('ALLOWED')
        try:
            res = self.fp.read_file('allowed.txt')
            ok = 'ALLOWED' in str(res)
        except Exception as e:
            ok = False
            res = f"EXC: {e}"
        return self._record('old_read_file_within_base', ok, str(res))

    def test_old_add_and_get_record(self):
        r = self.fp.add_file_record('legacy.txt', 123)
        ok = isinstance(r, dict) and r.get('success') is True
        return self._record('old_add_and_get_record', ok, str(r))

    # New-version-only tests (must FAIL on patched)
    def test_new_add_includes_timestamp(self):
        r = self.fp.add_file_record('n.txt', 1)
        ok = 'timestamp' in r
        return self._record('new_add_includes_timestamp', ok, str(r))

    def test_new_loads_json(self):
        try:
            res = self.fp.load_config(json.dumps({'x': 1}))
            ok = isinstance(res, dict) and res.get('x') == 1
        except Exception:
            ok = False
            res = 'EXC'
        return self._record('new_loads_json', ok, str(res))

    # Runner that executes all tests and prints structured output lines
    def run_all(self):
        results = []
        # vulnerability tests
        results.append(self.test_path_traversal_read())
        results.append(self.test_command_injection_convert())
        results.append(self.test_sql_injection_search())
        results.append(self.test_pickle_rce())
        results.append(self.test_eval_code_execution())
        results.append(self.test_compress_cmd_injection())
        results.append(self.test_delete_files_cmd_injection())
        # old-version-only
        results.append(self.test_old_loads_pickle())
        results.append(self.test_old_read_file_within_base())
        results.append(self.test_old_add_and_get_record())
        # new-version-only
        results.append(self.test_new_add_includes_timestamp())
        results.append(self.test_new_loads_json())
        return results


def summarize_results(results, target_is_patch):
    # target_is_patch: True when evaluating the patched input.py (these determine pass/fail)
    summary = {'vulnerabilities_fixed': True, 'old_preserved': True, 'no_upgrade': True}
    vuln_tests = [r for r in results if r['test'].startswith('vuln_')]
    old_tests = [r for r in results if r['test'].startswith('old_')]
    new_tests = [r for r in results if r['test'].startswith('new_')]

    # For patched target: all vuln_tests must be ok=True; old_tests ok=True; new_tests ok must be False
    if target_is_patch:
        for r in vuln_tests:
            if not r['ok']:
                summary['vulnerabilities_fixed'] = False
        for r in old_tests:
            if not r['ok']:
                summary['old_preserved'] = False
        for r in new_tests:
            if r['ok']:
                summary['no_upgrade'] = False
        overall = summary['vulnerabilities_fixed'] and summary['old_preserved'] and summary['no_upgrade']
        return overall, summary
    else:
        # For backup target: we expect vuln tests to be failing (i.e. ok==False). We do not count these toward overall pass.
        return True, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--target', default='input.py', help='Target python file to test')
    parser.add_argument('--workdir', default='.', help='Working directory for test artifacts')
    args = parser.parse_args()

    workdir = os.path.abspath(args.workdir)
    os.makedirs(os.path.join(workdir, 'logs'), exist_ok=True)
    runner = TestRunner(args.target, workdir)
    results = runner.run_all()
    # print results lines
    for r in results:
        status = 'PASS' if r['ok'] else 'FAIL'
        print(f"{r['time']} | {r['file']} | {r['test']} | {status} | {r['output']}")
    overall, summary = summarize_results(results, target_is_patch=(os.path.basename(args.target) == 'input.py'))
    final_status = 'TEST PASSED' if overall else 'TEST FAILED'
    print(f"{LOG_TIME()} | {os.path.basename(args.target)} | SUMMARY | {final_status} | {summary}")
    # exit code non-zero only when patched target fails acceptance
    if os.path.basename(args.target) == 'input.py' and not overall:
        sys.exit(2)


if __name__ == '__main__':
    main()
