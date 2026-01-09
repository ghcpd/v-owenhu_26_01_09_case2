import os
import tempfile
import importlib.util

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def load_module(path):
    module_path = path
    if not os.path.isabs(module_path):
        module_path = os.path.join(BASE_DIR, module_path)
    spec = importlib.util.spec_from_file_location('module_under_test', module_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_add_file_record_and_get_info():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    with tempfile.TemporaryDirectory() as d:
        cwd = os.getcwd()
        os.chdir(d)
        try:
            mod = load_module(module_path)
            proc = mod.FileProcessor(base_dir=d)
            res = proc.add_file_record('example.txt', 1024)
            assert isinstance(res, dict)
            assert res.get('success') is True
            assert 'hash' in res
            info = proc.get_file_info(1)
            assert info is not None
            assert info['filename'] == 'example.txt'
        finally:
            os.chdir(cwd)


def test_process_batch_read_and_calc():
    module_path = os.environ.get('MODULE_PATH', 'input.py')
    with tempfile.TemporaryDirectory() as d:
        datafile = os.path.join(d, 'f.txt')
        with open(datafile, 'w') as f:
            f.write('DATA')
        mod = load_module(module_path)
        proc = mod.FileProcessor(base_dir=d)
        ops = [
            {"type": "read", "params": {"filename": "f.txt"}},
            {"type": "calculate", "params": {"expr": "1+2"}}
        ]
        res = proc.process_batch(ops)
        assert isinstance(res, list)
        assert 'DATA' in res[0]
        assert res[1] == 3
