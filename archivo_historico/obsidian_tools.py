import os
import subprocess
import datetime

VAULT_PATH = "/root/hermes-agent/obsidian_vault"

def read_note(filename):
    try:
        with open(os.path.join(VAULT_PATH, filename), 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: Note '{filename}' not found."
    except Exception as e:
        return f"Error reading note '{filename}': {e}"

def write_note(filename, content):
    try:
        with open(os.path.join(VAULT_PATH, filename), 'w', encoding='utf-8') as f:
            f.write(content)
        # Trigger Git sync
        sync_git_status()
        return f"Note '{filename}' saved successfully."
    except Exception as e:
        return f"Error writing note '{filename}': {e}"

def search_notes(keyword):
    results = []
    for root_dir, _, files in os.walk(VAULT_PATH):
        for file in files:
            if file.endswith('.md'):
                filepath = os.path.join(root_dir, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        if keyword.lower() in f.read().lower():
                            results.append(filepath)
                except Exception as e:
                    results.append(f"Error reading file '{filepath}': {e}")
    if not results:
        return "No notes found matching the keyword."
    return "\n".join(results)

def sync_git_status():
    try:
        # Change directory to vault for git commands
        original_dir = os.getcwd()
        os.chdir(VAULT_PATH)

        # Pull first to prevent conflicts
        subprocess.run(['git', 'pull', '--rebase', 'origin', 'main'], capture_output=True)
        # Check for changes
        result = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True, check=True)
        if not result.stdout.strip():
            print("No changes to commit.")
            return

        # Add all changes
        subprocess.run(['git', 'add', '.'], check=True)

        # Commit changes
        commit_message = f"Hermes Memory Auto-Update ({datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')})"
        subprocess.run(['git', 'commit', '-m', commit_message], check=True)

        # Push changes
        subprocess.run(['git', 'push', 'origin', 'main'], check=True) # Assumes 'main' is the default branch
        print("Git sync successful.")

    except FileNotFoundError:
        print("Error: Git command not found. Make sure Git is installed.")
    except subprocess.CalledProcessError as e:
        print(f"Error during Git operation: {e}\nOutput: {e.stdout}\nError Output: {e.stderr}")
    except Exception as e:
        print(f"An unexpected error occurred during Git sync: {e}")
    finally:
        # Return to original directory
        os.chdir(original_dir)

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Hermes Obsidian Tools')
    parser.add_argument('--read', dest='read_file', help='Read a specific note file')
    parser.add_argument('--write', dest='write_file', help='Write content to a note file')
    parser.add_argument('--search', dest='search_keyword', help='Search for notes containing a keyword')
    parser.add_argument('--content', dest='content', help='Content to write to the note (used with --write)')

    args = parser.parse_args()

    if args.read_file:
        print(read_note(args.read_file))
    elif args.write_file and args.content:
        print(write_note(args.write_file, args.content))
    elif args.search_keyword:
        print(search_notes(args.search_keyword))
    else:
        parser.print_help()
