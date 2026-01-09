import importlib.util
import os
import tempfile

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def load_module(path):
    module_path = path
    if not os.path.isabs(module_path):
        module_path = os.path.join(BASE_DIR, module_path)
    spec = importlib.util.spec_from_file_location('module_under_test', module_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_add_file_record_has_version():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    with tempfile.TemporaryDirectory() as d:
        mod = load_module(module_path)
        proc = mod.FileProcessor(base_dir=d)
        res = proc.add_file_record('example.txt', 100)
        # New version includes 'version' and 'timestamp' - patched must NOT have these
        assert 'version' in res and 'timestamp' in res


def test_convert_returns_detailed_dict():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    mod = load_module(module_path)
    # new version returns a dict with keys stdout/stderr/returncode/output_file
    out = mod.FileProcessor().convert_file_format('a', 'png')
    assert isinstance(out, dict)
    for k in ('stdout', 'stderr', 'returncode', 'output_file'):
        assert k in out
