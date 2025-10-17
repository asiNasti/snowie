import sys
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.get_files_info import available_functions, call_function

def main():
    if len(sys.argv) < 2:
        sys.exit(1)

    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    system_prompt = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""

    user_prompt = sys.argv[1]

    verbose = False
    if len(sys.argv) == 3 and sys.argv[2] == "--verbose":
        verbose = True

    messages = [
    types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ]

    for _ in range(20):
        response = client.models.generate_content(
            model='gemini-2.0-flash-001', 
            contents=messages,
            config=types.GenerateContentConfig(
                tools=[available_functions],
                system_instruction=system_prompt
            )
        )

        for candidat in response.candidates:
            if candidat.content.parts:
                messages.append(candidat.content)

        function_calls = []
        if response.candidates and response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                if part.function_call:
                    function_calls.append(part.function_call)

        if response.function_calls != None:
            for function_call_part in function_calls:
                function_call_result = call_function(function_call_part, verbose)

                try:
                    function_response_data = function_call_result.parts[0].function_response.response
                except (AttributeError, IndexError):
                    raise Exception(f"Fatal Error: The function call result is improperly formatted")
                
                if verbose:
                    print(f"-> {function_response_data}")

                messages.append(function_call_result)
        else:
            print(response.text)
            break


    prompt_tokens = response.usage_metadata.prompt_token_count
    response_tokens = response.usage_metadata.candidates_token_count

    if len(sys.argv) == 3 and sys.argv[2] == "--verbose":
        print(f"User prompt: {user_prompt}")
        print(f"Prompt tokens: {prompt_tokens}")
        print(f"Response tokens: {response_tokens}")



if __name__ == "__main__":
    main()
