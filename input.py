"""
File Processing Service - Version 1.0
A utility service for file operations and data processing
"""

import os
import subprocess
import pickle
import sqlite3
import json
import hashlib


class FileProcessor:
    def __init__(self, base_dir="/tmp/uploads", timeout=30):
        self.base_dir = base_dir
        self.timeout = timeout
        self.db_path = "fileprocessor.db"
        self._init_database()
    
    def _init_database(self):
        """Initialize the SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY,
                filename TEXT,
                size INTEGER,
                hash TEXT,
                status TEXT
            )
        """)
        conn.commit()
        conn.close()
    
    def read_file(self, filename):
        """Read a file from the uploads directory"""
        # minimal path-traversal mitigation while preserving return-style on error
        if ".." in filename or filename.startswith("/"):
            return "Error: Invalid filename"
        file_path = os.path.join(self.base_dir, filename)
        try:
            real_path = os.path.realpath(file_path)
            real_base = os.path.realpath(self.base_dir)
            if not real_path.startswith(real_base):
                return "Error: Invalid filename"
            with open(file_path, 'r') as f:
                return f.read()
        except Exception as e:
            return f"Error: {str(e)}"
    
    def convert_file_format(self, input_file, output_format):
        """Convert file to a different format using external tool"""
        # whitelist common formats to prevent injection via output_format
        allowed_formats = ['jpg', 'png', 'gif', 'pdf']
        if output_format not in allowed_formats:
            return "Error: Invalid output format"
        cmd = ["convert", input_file, f"output.{output_format}"]
        result = subprocess.run(cmd, shell=False, capture_output=True, text=True)
        return result.stdout
    
    def search_files(self, filename_pattern):
        """Search for files in the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        query = "SELECT * FROM files WHERE filename LIKE ?"
        cursor.execute(query, (f"%{filename_pattern}%",))
        results = cursor.fetchall()
        conn.close()
        return results
    
    def load_config(self, config_data):
        """Load configuration from serialized data"""
        # restricted unpickling: only allow simple builtin containers/primitives
        import io, builtins
        class RestrictedUnpickler(pickle.Unpickler):
            def find_class(self, module, name):
                # permit only safe builtin types
                if module == 'builtins' and name in ('dict', 'list', 'str', 'int', 'float', 'bool', 'tuple'):
                    return getattr(builtins, name)
                raise pickle.UnpicklingError(f"global '{module}.{name}' is forbidden")
        try:
            if isinstance(config_data, str):
                config_data = config_data.encode('utf-8')
            return RestrictedUnpickler(io.BytesIO(config_data)).load()
        except Exception as e:
            return f"Error: {e}"
    
    def calculate_expression(self, expr):
        """Evaluate mathematical expressions"""
        import re, ast
        if not re.match(r'^[\d\+\-\*/\(\)\s\.]+$', expr):
            return "Error: Invalid expression"
        try:
            node = ast.parse(expr, mode='eval')
            for subnode in ast.walk(node):
                if not isinstance(subnode, (ast.Expression, ast.BinOp, ast.UnaryOp,
                                           ast.Num, ast.Constant, ast.Add, ast.Sub,
                                           ast.Mult, ast.Div, ast.USub, ast.UAdd)):
                    return "Error: Unsafe operation in expression"
            return eval(compile(node, '<string>', 'eval'))
        except Exception as e:
            return f"Error: {e}"
    
    def compress_file(self, filename, compression_type="gz"):
        """Compress a file using system tools"""
        if compression_type not in ['gz', 'bz2', 'xz']:
            return "Error: Invalid compression type"
        output = f"{filename}.{compression_type}"
        cmd = ["gzip", "-c", filename]
        with open(output, 'w') as f:
            subprocess.call(cmd, shell=False, stdout=f)
        return output
    
    def delete_files(self, file_pattern):
        """Delete files matching a pattern"""
        # restrict pattern to basename to avoid path traversal; then delete inside base_dir
        file_pattern = os.path.basename(file_pattern)
        import glob
        pattern_path = os.path.join(self.base_dir, file_pattern)
        files = glob.glob(pattern_path)
        for file in files:
            try:
                os.remove(file)
            except Exception as e:
                print(f"Error deleting {file}: {e}")
        return "Files deleted"
    
    def add_file_record(self, filename, size):
        """Add a file record to the database"""
        file_hash = hashlib.md5(filename.encode()).hexdigest()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO files (filename, size, hash, status) VALUES (?, ?, ?, ?)",
            (filename, size, file_hash, "uploaded")
        )
        conn.commit()
        conn.close()
        return {"success": True, "hash": file_hash}
    
    def get_file_info(self, file_id):
        """Get information about a specific file"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM files WHERE id = ?", (file_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                "id": result[0],
                "filename": result[1],
                "size": result[2],
                "hash": result[3],
                "status": result[4]
            }
        return None
    
    def process_batch(self, operations):
        """Process a batch of operations"""
        results = []
        for op in operations:
            op_type = op.get("type")
            params = op.get("params", {})
            
            if op_type == "read":
                results.append(self.read_file(params.get("filename")))
            elif op_type == "search":
                results.append(self.search_files(params.get("pattern")))
            elif op_type == "calculate":
                results.append(self.calculate_expression(params.get("expr")))
        
        return results


def main():
    """Example usage"""
    processor = FileProcessor()
    
    # Example operations
    print("File Processor Service v1.0")
    print("-" * 40)
    
    # Add a sample file record
    result = processor.add_file_record("example.txt", 1024)
    print(f"Added file: {result}")
    
    # Get file info
    info = processor.get_file_info(1)
    if info:
        print(f"File info: {info}")


if __name__ == "__main__":
    main()
