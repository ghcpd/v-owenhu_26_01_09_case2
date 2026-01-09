import os
import sys
import time
import importlib.util

LOG_TIME = lambda: time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())


def load_module_from_path(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_tests():
    cwd = os.getcwd()
    # Prepare test workspace
    test_dir = os.path.join(cwd, "test_data")
    os.makedirs(test_dir, exist_ok=True)

    outside_file = os.path.join(cwd, "outside.txt")
    with open(outside_file, "w") as f:
        f.write("OUTSIDE_CONTENT")

    # Load backup and patched modules
    backup_mod = load_module_from_path(os.path.join(cwd, "input_backup.py"), "input_backup")
    patched_mod = load_module_from_path(os.path.join(cwd, "input.py"), "input_patched")

    results = []

    # ---------- Vulnerability tests ----------
    # 1) Path traversal: backup should allow reading ../outside.txt, patched should block
    bp = backup_mod.FileProcessor(base_dir=test_dir)
    pt = patched_mod.FileProcessor(base_dir=test_dir)

    test_name = "path_traversal"
    try:
        out_bp = bp.read_file("../outside.txt")
    except Exception as e:
        out_bp = f"EXCEPTION: {e}"
    try:
        out_pt = pt.read_file("../outside.txt")
    except Exception as e:
        out_pt = f"EXCEPTION: {e}"

    vuln_pass = ("OUTSIDE_CONTENT" in str(out_bp)) and ("OUTSIDE_CONTENT" not in str(out_pt))
    results.append(("vulnerability", test_name, out_bp, out_pt, vuln_pass))

    # 2) Unsafe deserialization (pickle): backup should load pickle, patched should fail
    import pickle
    payload = pickle.dumps({"insecure": True})
    test_name = "unsafe_deserialization"
    try:
        out_bp = bp.load_config(payload)
    except Exception as e:
        out_bp = f"EXCEPTION: {e}"
    try:
        out_pt = pt.load_config(payload)
    except Exception as e:
        out_pt = f"EXCEPTION: {e}"

    vuln_pass = (isinstance(out_bp, dict) and (not isinstance(out_pt, dict)))
    results.append(("vulnerability", test_name, out_bp, out_pt, vuln_pass))

    # 3) Arbitrary code execution via eval: backup should evaluate arbitrary expression, patched should reject
    test_name = "unsafe_eval"
    expr = "__import__('os').getcwd()"
    try:
        out_bp = bp.calculate_expression(expr)
    except Exception as e:
        out_bp = f"EXCEPTION: {e}"
    try:
        out_pt = pt.calculate_expression(expr)
    except Exception as e:
        out_pt = f"EXCEPTION: {e}"

    vuln_pass = (isinstance(out_bp, str) or isinstance(out_bp, bytes)) and (isinstance(out_pt, Exception) or (isinstance(out_pt, str) and out_pt.startswith("EXCEPTION")) or (not (isinstance(out_pt, str))))
    # More direct check: patched should have raised ValueError
    vuln_pass = ("EXCEPTION" not in str(out_bp)) and ("Invalid expression" in str(out_pt) or "EXCEPTION" in str(out_pt))
    results.append(("vulnerability", test_name, out_bp, out_pt, vuln_pass))

    # 4) SQL injection via search pattern: backup should be exploitable, patched should not
    test_name = "sql_injection_search"
    # Use a fresh DB file per instance
    dbpath = os.path.join(cwd, "test_files.db")
    # Ensure a clean DB
    try:
        if os.path.exists(dbpath):
            os.remove(dbpath)
    except Exception:
        pass

    bp = backup_mod.FileProcessor(base_dir=test_dir)
    pt = patched_mod.FileProcessor(base_dir=test_dir)
    bp.db_path = dbpath
    pt.db_path = dbpath
    # Initialize the fresh DB file (the constructor already created the default DB file)
    bp._init_database()
    pt._init_database()

    # Add two distinct records
    bp.add_file_record("private.txt", 100)
    bp.add_file_record("public.txt", 200)

    # Malicious pattern that closes the LIKE and injects OR 1=1 --
    malicious = "' OR 1=1 -- "
    try:
        out_bp = bp.search_files(malicious)
    except Exception as e:
        out_bp = f"EXCEPTION: {e}"
    try:
        out_pt = pt.search_files(malicious)
    except Exception as e:
        out_pt = f"EXCEPTION: {e}"

    # If backup returns both rows and patched does not, the test passes
    vuln_pass = (isinstance(out_bp, list) and len(out_bp) >= 2) and (isinstance(out_pt, list) and len(out_pt) < len(out_bp))
    results.append(("vulnerability", test_name, out_bp, out_pt, vuln_pass))

    # ---------- Old-version-only tests (must PASS on patched) ----------
    ov_results = []
    test_name = "legacy_add_file_record"
    try:
        res = pt.add_file_record("legacy.txt", 123)
        out_pt = res
        ok = isinstance(res, dict) and res.get("success") is True and "hash" in res
    except Exception as e:
        out_pt = f"EXCEPTION: {e}"
        ok = False
    ov_results.append((test_name, out_pt, ok))

    # ---------- New-version-only tests (must FAIL on patched) ----------
    nv_results = []
    test_name = "new_add_file_record_fields"
    try:
        res = pt.add_file_record("example.txt", 1024)
        out_pt = res
        # New version 2.0 includes timestamp and version keys
        has_new_fields = isinstance(res, dict) and ("timestamp" in res or "version" in res)
    except Exception as e:
        out_pt = f"EXCEPTION: {e}"
        has_new_fields = False
    # This test is expected to FAIL on patched (i.e., has_new_fields should be False)
    nv_results.append((test_name, out_pt, not has_new_fields))

    # Print a structured report to stdout (each test with timestamp and details)
    overall_ok = True

    for kind, name, out_bp, out_pt, ok in results:
        ts = LOG_TIME()
        print(f"{ts} | {kind} | {name} | input_backup.py output: {out_bp}")
        print(f"{ts} | {kind} | {name} | input.py output: {out_pt}")
        status = "PASS" if ok else "FAIL"
        print(f"{ts} | {kind} | {name} | {status}")
        # For vulnerability tests: failures on patched input.py count as real failures
        if not ok:
            overall_ok = False

    for name, out_pt, ok in ov_results:
        ts = LOG_TIME()
        print(f"{ts} | old-version-only | {name} | input.py output: {out_pt}")
        print(f"{ts} | old-version-only | {name} | {'PASS' if ok else 'FAIL'}")
        if not ok:
            overall_ok = False

    for name, out_pt, ok in nv_results:
        ts = LOG_TIME()
        print(f"{ts} | new-version-only | {name} | input.py output: {out_pt}")
        print(f"{ts} | new-version-only | {name} | {'PASS (expected failure)' if ok else 'UNEXPECTED PASS'}")
        # nv_results are expected to be True (i.e., they should fail new-version checks). If they are False, that's a problem.
        if not ok:
            overall_ok = False

    return overall_ok


if __name__ == '__main__':
    ok = run_tests()
    sys.exit(0 if ok else 1
)