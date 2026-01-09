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
        file_path = self.base_dir + "/" + filename
        try:
            with open(file_path, 'r') as f:
                return f.read()
        except Exception as e:
            return f"Error: {str(e)}"
    
    def convert_file_format(self, input_file, output_format):
        """Convert file to a different format using external tool"""
        cmd = f"convert {input_file} output.{output_format}"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return result.stdout
    
    def search_files(self, filename_pattern):
        """Search for files in the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        query = f"SELECT * FROM files WHERE filename LIKE '%{filename_pattern}%'"
        cursor.execute(query)
        results = cursor.fetchall()
        conn.close()
        return results
    
    def load_config(self, config_data):
        """Load configuration from serialized data"""
        config = pickle.loads(config_data)
        return config
    
    def calculate_expression(self, expr):
        """Evaluate mathematical expressions"""
        result = eval(expr)
        return result
    
    def compress_file(self, filename, compression_type="gz"):
        """Compress a file using system tools"""
        output = f"{filename}.{compression_type}"
        cmd = f"gzip -c {filename} > {output}"
        subprocess.call(cmd, shell=True)
        return output
    
    def delete_files(self, file_pattern):
        """Delete files matching a pattern"""
        cmd = f"rm -f {self.base_dir}/{file_pattern}"
        result = subprocess.run(cmd, shell=True, capture_output=True)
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
