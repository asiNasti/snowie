import os
import subprocess
from google.genai import types

MAX_CHARS = 10000



def get_files_info(working_directory, directory="."):
    full_path = os.path.join(working_directory, directory)
    full_path = os.path.abspath(full_path)
    base_path = os.path.abspath(working_directory)

    if not full_path.startswith(base_path):
        return f'\tError: Cannot list "{directory}" as it is outside the permitted working directory'
    
    if not os.path.isdir(full_path):
        return f'\tError: "{directory}" is not a directory'
    
    try:
        output = ''
        content_of_dir = os.listdir(full_path)
        for dir in content_of_dir:
            dir_path = os.path.join(full_path, dir)
            file_size = os.path.getsize(dir_path)
            is_dir = os.path.isdir(dir_path)

            output += f"- {dir}: file_size={file_size} bytes, is_dir={is_dir}\n"
        return output.strip()
    except Exception as e:
        return f"\tError: {str(e)}"
    

def get_file_content(working_directory, file_path):
    full_file_path = os.path.join(working_directory, file_path)
    abs_working_dir = os.path.abspath(working_directory)
    abs_file_path = os.path.abspath(full_file_path)

    try:  
        if not abs_file_path.startswith(abs_working_dir):
            return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
        if not os.path.isfile(full_file_path):
            return f'Error: File not found or is not a regular file: "{file_path}"'
        with open(full_file_path, "r") as f:
            text_content = f.read(MAX_CHARS)
        if os.path.getsize(abs_file_path) > MAX_CHARS:
            text_content += f'\n[...File "{file_path}" truncated at {MAX_CHARS} characters]'
        return text_content
    except Exception as e:
        return f"\tError: {str(e)}"
    
def write_file(working_directory, file_path, content):
    full_file_path = os.path.join(working_directory, file_path)
    abs_working_dir = os.path.abspath(working_directory)
    abs_file_path = os.path.abspath(full_file_path)

    try:  
        if not abs_file_path.startswith(abs_working_dir):
            return f'Error: Cannot open "{file_path}" as it is outside the permitted working directory'
        os.makedirs(os.path.dirname(abs_file_path), exist_ok=True)

        with open(full_file_path, "w") as f:
            f.write(content)
        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    
    except Exception as e:
        return f"\tError: {str(e)}"        

def run_python_file(working_directory, file_path, args=[]):
    full_file_path = os.path.join(working_directory, file_path)
    abs_working_dir = os.path.abspath(working_directory)
    abs_file_path = os.path.abspath(full_file_path)

    try:  
        if not abs_file_path.startswith(abs_working_dir):
            return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
        if not os.path.exists(full_file_path):
            return f'Error: File "{file_path}" not found.'
        if not file_path.endswith('.py'):
            return f'Error: "{file_path}" is not a Python file.'
        
        result = subprocess.run(["python3", file_path] + args,
            capture_output=True,
            text=True,
            cwd=working_directory,
            timeout=30)
        output = ''
        if result.stdout:
            output += f"STDOUT: {result.stdout}"
        if result.stderr:
            output += f"STDERR: {result.stderr}"
        if result.returncode != 0:
            output += f"Process exited with code {result.returncode}"
        if not output.strip():
            output =  "No output produced."
        return output
    
    except Exception as e:
        return f"Error: executing Python file: {e}"
    

schema_get_files_info = types.FunctionDeclaration(
name="get_files_info",
description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
parameters=types.Schema(
    type=types.Type.OBJECT,
    properties={
        "directory": types.Schema(
            type=types.Type.STRING,
            description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)

schema_get_file_content = types.FunctionDeclaration(
name="get_file_content",
description="Reads and returns the contents of the specified file, using a path relative to the working directory.",
parameters=types.Schema(
    type=types.Type.OBJECT,
    properties={
        "file_path": types.Schema(
            type=types.Type.STRING,
            description="The path to the file whose content should be read, relative to the working directory.",
            ),
        },
    ),
)

schema_run_python_file = types.FunctionDeclaration(
name="run_python_file",
description="Executes a Python file with optional command-line arguments. This function is used when the user asks to run, execute, or test a Python script.",
parameters=types.Schema(
    type=types.Type.OBJECT,
    properties={
        "file_path": types.Schema(
            type=types.Type.STRING,
            description="The path to the Python file to execute. The path must be relative to the working directory.",
            ),
        "arguments": types.Schema(
            type=types.Type.STRING,
            description="Optional arguments to pass to the Python file during execution (e.g., 'arg1 arg2'). If multiple arguments are needed, they should be a single string separated by spaces.",
            ),
        },
    ),
)

schema_write_file = types.FunctionDeclaration(
name="write_file",
description="Writes or overwrites content to the specified file. This function is used when the user asks to create a new file or modify the content of an existing one.",
parameters=types.Schema(
    type=types.Type.OBJECT,
    properties={
        "file_path": types.Schema(
            type=types.Type.STRING,
            description="The path to the file to write to (or create). The path must be relative to the working directory.",
            ),
        "content": types.Schema(
            type=types.Type.STRING,
            description="The entire content to be written to the file. This will overwrite any existing content.",
            ),
        },
    ),
)

available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_run_python_file,
        schema_write_file,
    ]
)

FUNCTION_MAP = {
    'get_files_info': get_files_info,
    'get_file_content': get_file_content,
    'run_python_file': run_python_file,
    'write_file': write_file
    }

WORKING_DIR = "./calculator"

def call_function(function_call_part, verbose=False):
    function_name = function_call_part.name
    args = function_call_part.args
    if verbose:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")

    
    if function_name not in FUNCTION_MAP:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={"error": f"Unknown function: {function_name}"},
                )
            ],
        )
    func_to_call = FUNCTION_MAP[function_name]
    args["working_directory"] = WORKING_DIR
    function_result = func_to_call(**args)

    return types.Content(
    role="tool",
    parts=[
        types.Part.from_function_response(
            name=function_name,
            response={"result": function_result},
        )
    ],
)