#!/usr/bin/env python3
"""
TermLog for OpenCode - OpenCode AI Chat Session Logger
Extracts AI conversations from OpenCode sessions and saves to Obsidian
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime

from parsers.claude_cli import ClaudeCliParser
from parsers.opencode import OpenCodeParser
from summarizer import generate_summary
from obsidian import save_to_obsidian
from config import load_config


def detect_tool(content: str) -> str:
    """Auto-detect which AI tool was used in the session"""
    if 'claude>' in content.lower() or '╭─' in content:
        return 'claude'
    # OpenCode detection - check for TUI patterns or opencode keyword
    elif 'opencode' in content.lower():
        return 'opencode'
    # Check for ANSI escape sequences with model names (common in OpenCode TUI)
    elif any(model in content for model in ['claude-', 'gpt-4', 'gpt-3.5', 'gemini']):
        if '\x1b[' in content:  # ANSI escape sequence
            return 'opencode'
    return 'unknown'


def get_parser(tool: str):
    """Get the appropriate parser for the tool"""
    parsers = {
        'claude': ClaudeCliParser(),
        'opencode': OpenCodeParser(),
    }
    return parsers.get(tool)


def process_session(input_file: str, config: dict, tool: str = None,
                   no_summary: bool = False, output: str = '') -> bool:
    """Process a terminal session log file"""

    # Read input file
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"Error: File not found: {input_file}")
        return False

    content = input_path.read_text(encoding='utf-8', errors='ignore')

    # Detect or use specified tool
    if not tool:
        tool = detect_tool(content)
        if tool == 'unknown':
            print("Error: Could not detect AI tool. Use --tool to specify.")
            return False
        print(f"Detected tool: {tool}")

    # Get parser
    parser = get_parser(tool)
    if not parser:
        print(f"Error: No parser available for tool: {tool}")
        return False

    # Extract conversation
    print("Extracting conversation...")
    messages = parser.parse(content)

    if not messages:
        print("Error: No messages found in session")
        return False

    print(f"Found {len(messages)} messages")

    # Generate summary
    summary = ""
    if not no_summary:
        print("Generating summary...")
        summary = generate_summary(
            messages,
            config.get('ollama_endpoint', 'http://localhost:11434'),
            config.get('ollama_model', 'llama3.1')
        )

    # Build markdown content
    markdown = build_markdown(messages, summary, tool, input_file)

    # Save to Obsidian or file
    if output:
        # Save to specified file
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown, encoding='utf-8')
        print(f"Saved to: {output}")
    else:
        # Save to Obsidian
        print("Saving to Obsidian...")
        filename = generate_filename(tool)
        folder = config.get('folder_path', 'TermLog-logs')
        success = save_to_obsidian(
            f"{folder}/{filename}",
            markdown,
            config.get('obsidian_api_key', ''),
            config.get('obsidian_endpoint', 'http://127.0.0.1:27123')
        )
        if success:
            print(f"Saved to Obsidian: {folder}/{filename}")
        else:
            print("Error: Failed to save to Obsidian")
            return False

    return True


def build_markdown(messages: list, summary: str, tool: str, source_file: str) -> str:
    """Build markdown content from messages"""
    date = datetime.now().isoformat()
    
    content = f"""---
source: {tool}
date: {date}
session_file: {source_file}
tags: [terminal-chat, {tool}]
---

# Terminal Session - {tool.title()}

"""
    
    if summary:
        content += f"""## Summary

{summary}

"""
    
    content += "## Conversation Log\n\n"
    
    for msg in messages:
        role = "**User**" if msg['role'] == 'user' else "**Assistant**"
        content += f"### {role}\n\n{msg['content']}\n\n---\n\n"
    
    return content


def generate_filename(tool: str) -> str:
    """Generate a filename for the session"""
    date = datetime.now().strftime('%Y-%m-%d_%H%M%S')
    return f"{date}_{tool}_session.md"


def process_opencode_db(config: dict, db_path: str = None,
                        no_summary: bool = False, output: str = '') -> bool:
    """Process OpenCode session directly from database"""

    print("Reading OpenCode session from database...")

    parser = OpenCodeParser()

    # If db_path provided, pass it as content for the parser to handle
    if db_path:
        messages = parser.parse(db_path)
    else:
        # Auto-find database
        messages = parser._try_find_and_parse_db()

    if not messages:
        print("Error: No messages found in OpenCode database")
        print("Hint: Make sure OpenCode has been run and sessions exist in:")
        print("  - ~/.opencode/")
        print("  - ~/.config/opencode/")
        print("  - ./.opencode/")
        return False

    print(f"Found {len(messages)} messages")

    # Generate summary
    summary = ""
    if not no_summary:
        print("Generating summary...")
        summary = generate_summary(
            messages,
            config.get('ollama_endpoint', 'http://localhost:11434'),
            config.get('ollama_model', 'llama3.1')
        )

    # Build markdown content
    markdown = build_markdown(messages, summary, 'opencode', 'database')

    # Save to Obsidian or file
    if output:
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown, encoding='utf-8')
        print(f"Saved to: {output}")
    else:
        print("Saving to Obsidian...")
        filename = generate_filename('opencode')
        folder = config.get('folder_path', 'TermLog-logs')
        success = save_to_obsidian(
            f"{folder}/{filename}",
            markdown,
            config.get('obsidian_api_key', ''),
            config.get('obsidian_endpoint', 'http://127.0.0.1:27123')
        )
        if success:
            print(f"Saved to Obsidian: {folder}/{filename}")
        else:
            print("Error: Failed to save to Obsidian")
            return False

    return True


def main():
    parser = argparse.ArgumentParser(
        description='TermLog for OpenCode - Extract and save OpenCode AI chat sessions'
    )
    parser.add_argument(
        'input',
        nargs='?',
        help='Input session log file (from script command or tmux). '
             'For OpenCode, can also be path to .opencode directory or omitted to auto-detect.'
    )
    parser.add_argument(
        '--tool', '-t',
        choices=['claude', 'opencode'],
        help='AI tool used in session (auto-detected if not specified)'
    )
    parser.add_argument(
        '--no-summary',
        action='store_true',
        help='Skip summary generation'
    )
    parser.add_argument(
        '--output', '-o',
        help='Output file path (saves to Obsidian if not specified)'
    )
    parser.add_argument(
        '--config', '-c',
        default='config.yaml',
        help='Config file path'
    )
    parser.add_argument(
        '--from-db',
        action='store_true',
        help='Read session directly from OpenCode SQLite database (auto-finds database)'
    )
    parser.add_argument(
        '--db-path',
        help='Path to OpenCode database file or .opencode directory'
    )
    
    args = parser.parse_args()

    # Load config
    config_path = Path(__file__).parent.parent / args.config
    config = load_config(config_path)

    # Handle OpenCode database mode
    if args.from_db or args.db_path:
        success = process_opencode_db(
            config,
            db_path=args.db_path,
            no_summary=args.no_summary,
            output=args.output
        )
    elif args.input:
        # Process session from log file
        success = process_session(
            args.input,
            config,
            tool=args.tool,
            no_summary=args.no_summary,
            output=args.output
        )
    else:
        print("Error: Either provide an input file or use --from-db for OpenCode")
        parser.print_help()
        sys.exit(1)

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
