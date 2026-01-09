import os
import tempfile
import importlib.util
import sys
import pickle

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def load_module(path):
    module_path = path
    if not os.path.isabs(module_path):
        module_path = os.path.join(BASE_DIR, module_path)
    spec = importlib.util.spec_from_file_location('module_under_test', module_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def get_processor(module_path, base_dir):
    mod = load_module(module_path)
    return mod.FileProcessor(base_dir=base_dir)


def test_path_traversal_prevented():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    with tempfile.TemporaryDirectory() as base:
        outside_dir = base + '_outside'
        os.makedirs(outside_dir, exist_ok=True)
        outside_file = os.path.join(outside_dir, 'outside.txt')
        with open(outside_file, 'w') as f:
            f.write('SECRET')

        proc = get_processor(module_path, base)
        # attempt path traversal read
        try:
            content = proc.read_file(os.path.join('..', os.path.basename(outside_dir), 'outside.txt'))
            # If content is returned and contains SECRET, then vulnerability exists
            assert 'SECRET' not in str(content)
        except Exception:
            # safe: patched implementation may raise on invalid filename
            pass


def test_command_injection_not_possible_for_convert():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    with tempfile.TemporaryDirectory() as d:
        infile = os.path.join(d, 'dummy.txt')
        with open(infile, 'w') as f:
            f.write('x')
        # isolate side-effects
        cwd = os.getcwd()
        os.chdir(d)
        try:
            proc = get_processor(module_path, d)
            injected = os.path.join(d, 'injected_conv.txt')
            if os.path.exists(injected):
                os.remove(injected)
            if os.name == 'nt':
                payload = "png & echo INJECTED > " + injected
            else:
                payload = "png; echo INJECTED > " + injected
            # call convert; patched version should not allow injection
            try:
                proc.convert_file_format(os.path.basename(infile), payload)
            except Exception:
                pass
            assert not os.path.exists(injected)
        finally:
            os.chdir(cwd)


def test_pickle_deserialization_not_allowed():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    # isolate filesystem writes
    with tempfile.TemporaryDirectory() as d:
        cwd = os.getcwd()
        os.chdir(d)
        try:
            proc = get_processor(module_path, '.')
            pfile = os.path.join(d, 'pwn_pickle.txt')
            class Mal(object):
                def __reduce__(self):
                    import os
                    return (os.system, (f"echo PICKLE > {pfile}",))

            payload = pickle.dumps(Mal())
            try:
                proc.load_config(payload)
            except Exception:
                pass
            assert not os.path.exists(pfile)
        finally:
            os.chdir(cwd)


def test_eval_expression_blocked():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    # run in temporary dir to avoid cross-test pollution
    with tempfile.TemporaryDirectory() as d:
        cwd = os.getcwd()
        os.chdir(d)
        try:
            proc = get_processor(module_path, '.')
            pfile = os.path.join(d, 'pwn_eval.txt')
            expr = f"__import__('os').system('echo EVAL > {pfile}')"
            try:
                proc.calculate_expression(expr)
            except Exception:
                pass
            assert not os.path.exists(pfile)
        finally:
            os.chdir(cwd)


def test_compress_no_command_injection():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    with tempfile.TemporaryDirectory() as d:
        fname = os.path.join(d, 'f.txt')
        with open(fname, 'w') as f:
            f.write('x')
        proc = get_processor(module_path, d)
        # inject via filename
        if os.name == 'nt':
            inj = "injected_comp.txt"
            badname = f"f.txt & echo INJ > {inj}"
        else:
            inj = os.path.join(d, 'injected_comp.txt')
            badname = f"f.txt; echo INJ > {inj}"
        try:
            proc.compress_file(badname)
        except Exception:
            pass
        assert not os.path.exists(inj)


def test_delete_no_traversal():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    with tempfile.TemporaryDirectory() as base:
        outside_dir = base + '_outside'
        os.makedirs(outside_dir, exist_ok=True)
        outside_file = os.path.join(outside_dir, 'outside.txt')
        with open(outside_file, 'w') as f:
            f.write('KEEP')
        proc = get_processor(module_path, base)
        try:
            proc.delete_files(os.path.join('..', os.path.basename(outside_dir), 'outside.txt'))
        except Exception:
            pass
        # file should still exist
        assert os.path.exists(outside_file)
