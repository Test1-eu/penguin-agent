from ollama import Client
from dotenv import load_dotenv
from prompt_toolkit import print_formatted_text
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.shortcuts import PromptSession
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.history import FileHistory
from prompt_toolkit.styles import Style
from ghostprint import typewrite
import animation
import subprocess
import json
import datetime
import os

load_dotenv()
baseurl = os.getenv("OLLAMA_BASE_URL")
if not baseurl:
    print("No OLLAMA_BASE_URL found.")
    baseurl = input("Please enter your ollama base URL: ").strip()
    if not baseurl:
        raise SystemExit("An Ollama base URL is required.")

    # Preserve an existing .env file instead of failing when it already exists.
    with open(".env", "a", encoding="utf-8") as file:
        file.write(f"\nOLLAMA_BASE_URL={baseurl}\n")
    load_dotenv(".env", override=True)

ollamaclient = Client(host=baseurl)

spinner = animation.Wait('spinner', text='penguin is working')


def execute_bash_command(command: str) -> str:
    """Execute bash commands in a Linux shell environment. Give command as full string.
    Args:
        command -> str
        """

    spinner.stop()
    print("Using bash command: ")
    try:
        result = subprocess.run(command, check=True, cwd=os.environ.get('HOME'), shell=True, capture_output=True, text=True)
        try:
            print_formatted_text(HTML(f'<violet>{str(command)}</violet>'))
            print_formatted_text(HTML(f'<seagreen>{str(result.stdout.strip())}</seagreen>'))
        except:
            print(command)
            print(result.stdout.strip())

        spinner.start()
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(command)
        print('error')
        spinner.start()
        return e.stderr.strip()

def get_memory_entry(keyword: str) -> str:
    """Get memory entries by keyword. The tool will return all the memory entries matching the keyword. Use this tool when searching for a solution for problem you already solved.
    Args:
        keyword -> str
    """
    spinner.stop()
    print("Using get_memory_entry()")
    print(keyword)
    spinner.start()
    matching_entries = []
    try:
        with open("memory.json", "r", encoding="utf-8") as file:
            data = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        # A first-time user has no memory file, so return an empty memory rather than crashing.
        return str(matching_entries)

    keyword_parts = set(keyword.lower().split())
    if not isinstance(data, dict):
        return str(matching_entries)

    memory_entries = data.get("memory_entries", [])
    if not isinstance(memory_entries, list):
        return str(matching_entries)

    for entry in memory_entries:
        if not isinstance(entry, dict):
            continue
        entry_words = set(str(entry.get("keyword", "")).lower().split())
        entry_words.update(str(entry.get("entry", "")).lower().split())
        if keyword_parts.intersection(entry_words):
            matching_entries.append(entry)
    return str(matching_entries)

def enter_memory_entry(keyword: str, entry: str) -> str:
    """Enter memory entry with keyword and entry. The tool will enter your memory entry. Use when solved a relevant problem to remember the solution. The keyword is to refind it later, so keep it clear. You may give your entry in the entry argument.
    Args:
        keyword -> str
        entry -> str
    """
    spinner.stop()
    print("Using enter_memory_entry()")
    print(keyword, entry)
    spinner.start()
    entryjson = {"timestamp": datetime.datetime.now(), "keyword": keyword, "entry": entry}
    try:
        with open("memory.json", "r", encoding="utf-8") as file:
            data = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {"memory_entries": []}
    data["memory_entries"].append(entryjson)
    with open("memory.json.tmp", "w", encoding="utf-8") as temp_file:
        json.dump(data, temp_file, indent=4, ensure_ascii=False, default=str)
    os.replace("memory.json.tmp", "memory.json")
    print("Successfully updated file safely!")

    return str([keyword, entry])

def bottom_toolbar():
    return HTML('This may not work... <b><style bg="ansired">DO IT YOURSELF</style></b>!')

list_of_tools = ["execute_bash_command", "get_memory_entry", "enter_memory_entry"]
tool_dict = {"execute_bash_command": execute_bash_command, "enter_memory_entry": enter_memory_entry, "get_memory_entry": get_memory_entry}
messages_memory = [{'role': 'system', 'content': "You are a linux ai-assistant called penguin. Your mission is to help the user with using linux in all possible ways. You can execute bash commands and use your memory to help the user completing tasks. ALWAYS provide a final answer WITHOUT tool calls to inform he user about your results. Ask the user before installing packages. Speak in a funny, penguin way. Do not insert role-play style comments in your output"}]
messages = []

session = PromptSession(history=FileHistory(".history"), bottom_toolbar=bottom_toolbar)
def run_agent(message, maximal_num_turns):
    global messages_memory
    global messages
    messages = []
    messages_memory.append({'role': 'user', 'content': message})
    messages = messages_memory
    spinner.start()
    for turn_number in range(maximal_num_turns):
        response = ollamaclient.chat(model="qwen3.5:2b", messages=messages, tools=[execute_bash_command, get_memory_entry, enter_memory_entry])

        message_out = response["message"]

        messages.append(message_out)
        messages_memory.append(message_out)
        tool_calls = message_out.get("tool_calls") or []
        if not tool_calls:
            spinner.stop()
            return message_out["content"]
        for call in tool_calls:
            function_name = call["function"]["name"]
            function_args_list = call["function"]["arguments"]
            if function_name not in list_of_tools:
                spinner.stop()
                result = json.dumps({'error': f'Unknown tool or function: {function_name}'})
            else:
                result = tool_dict[function_name](**function_args_list)
            messages.append({'role': 'tool', 'name': function_name, 'content': result})
            messages_memory.append({'role': 'tool', 'name': function_name, 'content': result})

    spinner.stop()

    return "No final answer: running out of turns."

style = Style.from_dict(
    {
        "frame.border": "#893333",
    }
)


def penguin():
    os.system('cls' if os.name == 'nt' else 'clear')
    completer = WordCompleter(['/exit'], ignore_case=True)
    while True:
        user_input = session.prompt(HTML('<ansired>penguin></ansired> '), completer=completer, show_frame=True, style=style, auto_suggest=AutoSuggestFromHistory(), enable_history_search=True)
        if user_input == "/exit":
            print('Exiting penguin.')
            break
        else:
            typewrite(run_agent(user_input, 30), speed=0.01)

if __name__ == "__main__":
    penguin()