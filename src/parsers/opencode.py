"""
OpenCode Parser - Supports both SQLite database and log file parsing
"""
import re
import os
import sqlite3
from pathlib import Path
from .base import BaseParser


class OpenCodeParser(BaseParser):
    """Parser for OpenCode sessions - supports database and log parsing"""

    def __init__(self):
        self.db_path = None

    def detect(self, content: str) -> bool:
        """Check if this is OpenCode output or database path"""
        # Check if it's a path to OpenCode database directory
        if content.strip().endswith('.opencode') or '/.opencode/' in content:
            return True
        # Check if content contains OpenCode TUI patterns
        content_lower = content.lower()
        if 'opencode' in content_lower:
            return True
        # Check for OpenCode TUI patterns (model names, common patterns)
        if any(pattern in content for pattern in ['claude-', 'gpt-4', 'gpt-3.5', 'gemini']):
            # Additional check for TUI-like output
            if self._has_tui_patterns(content):
                return True
        return False

    def _has_tui_patterns(self, content: str) -> bool:
        """Check for TUI-specific patterns in content"""
        # OpenCode TUI uses specific patterns
        patterns = [
            r'\x1b\[',  # ANSI escape sequences
            r'─{3,}',   # Box drawing characters
            r'│',       # Vertical box drawing
            r'┌|┐|└|┘', # Box corners
        ]
        for pattern in patterns:
            if re.search(pattern, content):
                return True
        return False

    def parse(self, content: str) -> list:
        """
        Parse OpenCode session - auto-detects if input is:
        1. Path to .opencode database directory
        2. Path to specific session SQLite file
        3. Raw TUI log content
        """
        content_stripped = content.strip()

        # Check if content is a path to database
        if os.path.exists(content_stripped):
            path = Path(content_stripped)
            if path.is_dir() and path.name == '.opencode':
                return self._parse_from_db_dir(path)
            elif path.suffix == '.db' or path.name == 'opencode.db':
                return self._parse_from_db_file(path)

        # Check for .opencode directory in common locations
        db_messages = self._try_find_and_parse_db()
        if db_messages:
            return db_messages

        # Fall back to log parsing
        return self._parse_log_content(content)

    def _try_find_and_parse_db(self) -> list:
        """Try to find OpenCode database in common locations"""
        possible_paths = [
            Path.home() / '.opencode',
            Path.home() / '.config' / 'opencode',
            Path.home() / '.local' / 'share' / 'opencode',
            Path.cwd() / '.opencode',
        ]

        for base_path in possible_paths:
            if base_path.exists():
                # Look for database files
                for db_file in ['opencode.db', 'sessions.db', 'data.db']:
                    db_path = base_path / db_file
                    if db_path.exists():
                        messages = self._parse_from_db_file(db_path)
                        if messages:
                            return messages
                # Check for any .db files
                for db_file in base_path.glob('*.db'):
                    messages = self._parse_from_db_file(db_file)
                    if messages:
                        return messages

        return []

    def _parse_from_db_dir(self, db_dir: Path) -> list:
        """Parse sessions from OpenCode database directory"""
        messages = []

        # Look for database files
        db_files = list(db_dir.glob('*.db')) + list(db_dir.glob('**/*.db'))

        for db_file in db_files:
            try:
                file_messages = self._parse_from_db_file(db_file)
                messages.extend(file_messages)
            except Exception as e:
                print(f"Warning: Could not parse {db_file}: {e}")

        return messages

    def _parse_from_db_file(self, db_path: Path) -> list:
        """Parse messages from a single SQLite database file"""
        messages = []

        try:
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Try to find messages table and its structure
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]

            # Look for messages or similar table
            message_table = None
            for table in tables:
                if 'message' in table.lower():
                    message_table = table
                    break

            if message_table:
                # Get column info
                cursor.execute(f"PRAGMA table_info({message_table})")
                columns = {row[1].lower(): row[1] for row in cursor.fetchall()}

                # Determine column names for role and content
                role_col = columns.get('role') or columns.get('type') or columns.get('sender')
                content_col = columns.get('content') or columns.get('text') or columns.get('message') or columns.get('body')

                if role_col and content_col:
                    # Get latest session's messages
                    session_col = columns.get('session_id') or columns.get('session') or columns.get('conversation_id')

                    if session_col:
                        # Get latest session
                        cursor.execute(f"""
                            SELECT DISTINCT {session_col} FROM {message_table}
                            ORDER BY rowid DESC LIMIT 1
                        """)
                        result = cursor.fetchone()
                        if result:
                            session_id = result[0]
                            cursor.execute(f"""
                                SELECT {role_col}, {content_col} FROM {message_table}
                                WHERE {session_col} = ?
                                ORDER BY rowid ASC
                            """, (session_id,))
                        else:
                            cursor.execute(f"SELECT {role_col}, {content_col} FROM {message_table} ORDER BY rowid ASC")
                    else:
                        cursor.execute(f"SELECT {role_col}, {content_col} FROM {message_table} ORDER BY rowid ASC")

                    for row in cursor.fetchall():
                        role = str(row[0]).lower()
                        content = str(row[1])

                        # Normalize role
                        if role in ['user', 'human']:
                            role = 'user'
                        elif role in ['assistant', 'ai', 'bot', 'model']:
                            role = 'assistant'

                        if content.strip():
                            messages.append({
                                'role': role,
                                'content': content.strip()
                            })

            conn.close()

        except sqlite3.Error as e:
            print(f"Database error: {e}")
        except Exception as e:
            print(f"Error reading database: {e}")

        return messages

    def _parse_log_content(self, content: str) -> list:
        """Parse messages from raw TUI log content"""
        messages = []

        # Remove ANSI escape sequences
        ansi_escape = re.compile(r'\x1b\[[0-9;]*[mGKHF]|\x1b\][^\x07]*\x07')
        clean_content = ansi_escape.sub('', content)

        # Remove common TUI artifacts
        clean_content = re.sub(r'[─│┌┐└┘├┤┬┴┼╭╮╰╯]+', '\n', clean_content)

        # Split into lines and process
        lines = clean_content.split('\n')

        current_role = None
        current_content = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            # Detect user input patterns
            if self._is_user_input_line(stripped):
                # Save previous message
                if current_role and current_content:
                    text = '\n'.join(current_content).strip()
                    if text:
                        messages.append({
                            'role': current_role,
                            'content': text
                        })
                    current_content = []

                current_role = 'user'
                # Extract user input after prompt
                user_text = self._extract_user_input(stripped)
                if user_text:
                    current_content.append(user_text)

            # Detect assistant response patterns
            elif self._is_assistant_marker(stripped):
                if current_role and current_content:
                    text = '\n'.join(current_content).strip()
                    if text:
                        messages.append({
                            'role': current_role,
                            'content': text
                        })
                    current_content = []
                current_role = 'assistant'

            # Skip system/tool output
            elif self._is_system_output(stripped):
                continue

            # Append content to current message
            elif current_role:
                current_content.append(stripped)

        # Save last message
        if current_role and current_content:
            text = '\n'.join(current_content).strip()
            if text:
                messages.append({
                    'role': current_role,
                    'content': text
                })

        return messages

    def _is_user_input_line(self, line: str) -> bool:
        """Check if line indicates user input"""
        patterns = [
            r'^❯\s+',       # OpenCode prompt
            r'^>\s+',       # Generic prompt
            r'^User:\s*',   # Explicit user marker
            r'^\$\s+',      # Shell prompt
            r'^>>>\s*',     # Python-like prompt
        ]
        return any(re.match(p, line) for p in patterns)

    def _extract_user_input(self, line: str) -> str:
        """Extract user input text after prompt"""
        patterns = [
            r'^❯\s+(.+)$',
            r'^>\s+(.+)$',
            r'^User:\s*(.+)$',
            r'^\$\s+(.+)$',
            r'^>>>\s*(.+)$',
        ]
        for pattern in patterns:
            match = re.match(pattern, line)
            if match:
                return match.group(1).strip()
        return line

    def _is_assistant_marker(self, line: str) -> bool:
        """Check if line marks start of assistant response"""
        patterns = [
            r'^Assistant:\s*',
            r'^AI:\s*',
            r'^Claude:\s*',
            r'^GPT:\s*',
        ]
        return any(re.match(p, line, re.IGNORECASE) for p in patterns)

    def _is_system_output(self, line: str) -> bool:
        """Check if line is system/tool output to skip"""
        skip_patterns = [
            r'^(Reading|Writing|Running|Executing)\s+',
            r'^(Tool|Command):\s*',
            r'^\[.*\]\s*$',  # Bracketed status messages
            r'^\.{3,}$',     # Progress dots
            r'^(Thinking|Processing)\.{0,3}$',
        ]
        return any(re.match(p, line, re.IGNORECASE) for p in skip_patterns)
