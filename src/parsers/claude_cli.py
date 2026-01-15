"""
Claude CLI Parser
"""
import re
from .base import BaseParser


class ClaudeCliParser(BaseParser):
    """Parser for Claude CLI sessions"""
    
    def detect(self, content: str) -> bool:
        """Check if this is Claude CLI output"""
        # Claude CLI uses '╭─' divider and 'claude>' prompt
        return 'claude>' in content.lower() or '╭─' in content
    
    def parse(self, content: str) -> list:
        """
        Parse Claude CLI session and extract user/assistant messages
        
        Claude CLI format:
        ╭─ cli prompt
        │ User prompt...
        ╰─
        
        Claude response...
        
        ╭─ cli prompt
        │ Another user prompt...
        ╰─
        """
        messages = []
        
        # Split by cli prompt divider
        sections = re.split(r'╭─.*?╰─', content)
        
        for section in sections:
            # Find user prompt (after │ and before ╰─)
            user_match = re.search(r'│\s*(.+?)(?=╰─)', section, re.DOTALL)
            # Find assistant response (after ╰─ and before next ╭─)
            assistant_text = re.split(r'╭─', section, maxsplit=1)[0].strip()
            
            if user_match and assistant_text:
                messages.append({
                    'role': 'user',
                    'content': user_match.group(1).strip()
                })
                
                # Clean up assistant response
                assistant_text = re.sub(r'^\s*│\s*', '', assistant_text, flags=re.MULTILINE)
                assistant_text = assistant_text.strip()
                
                if assistant_text:
                    messages.append({
                        'role': 'assistant',
                        'content': assistant_text
                    })
        
        return messages
