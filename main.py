# Built ins
import os
import argparse

# Environment loader
from dotenv import load_dotenv

# Google gemini imports
from google import genai
from google.genai import types

# Project imports
from prompts import system_prompt
from call_function import *

def main():
    # Take arguments from input
    parser = argparse.ArgumentParser(description="Chatbot")
    parser.add_argument("user_prompt", type=str, help="User prompt")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()
    messages = [types.Content(role="user", parts=[types.Part(text=args.user_prompt)])]

    # Grab API key for gemini
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(".env file or Gemini API key missing")
    client = genai.Client(api_key=api_key)

    # Amount of loops is limited to prevent excessive token usage
    for _ in range(20):
        response = client.models.generate_content(
        model='gemini-2.5-flash', contents=messages,
        config=types.GenerateContentConfig(tools=[available_functions], system_instruction=system_prompt)
        )

        # Keep track of previous calls/responses for context
        if response.candidates:
            for candidate in response.candidates:
                messages.append(candidate.content)
    

        if not response.usage_metadata:
            raise RuntimeError("Client model response generation failed")

        meta_data = response.usage_metadata

        # verbose argument logic
        if args.verbose:
            print(f"User prompt: {args.user_prompt}")
            print(f"Prompt tokens: {meta_data.prompt_token_count}")
            print(f"Response tokens: {meta_data.candidates_token_count}")

        # Gather the results of the function calls
        if response.function_calls:
            function_results = []
            for func in response.function_calls:
                function_call_result = call_function(func, args.verbose)
                if not function_call_result.parts:
                    raise Exception("Error: function call aborted")
                if not function_call_result.parts[0].function_response:
                    raise Exception("Error: function returned unexpected result")
                if not function_call_result.parts[0].function_response.response:
                    raise Exception("Error: function returned unexpected result")

                function_results.append(function_call_result.parts[0])

                if args.verbose:
                    print(f"-> {function_call_result.parts[0].function_response.response}")

            # Add function results for context        
            messages.append(types.Content(role="user", parts=function_results))
        # End loop if too many calls are needed OR final response is reached
        else:    
            break
    if response.text:
        print(response.text)
    else:
        exit(1)


if __name__ == "__main__":
    main()
