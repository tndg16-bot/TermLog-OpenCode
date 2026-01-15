"""
OpenCode Parser
"""
import re
from .base import BaseParser


class OpenCodeParser(BaseParser):
    """Parser for OpenCode sessions"""
    
    def detect(self, content: str) -> bool:
        """Check if this is OpenCode output"""
        # OpenCode uses specific patterns
        return 'SessionVault' in content or 'opencode' in content.lower()
    
    def parse(self, content: str) -> list:
        """
        Parse OpenCode session and extract user/assistant messages
        
        OpenCode format varies, so we use pattern matching
        """
        messages = []
        
        # Pattern for [SessionVault] or similar prefixes
        # User messages typically have certain prefixes or indicators
        # Assistant responses are the main content
        
        lines = content.split('\n')
        current_role = None
        current_content = []
        
        for line in lines:
            # Check for role indicators
            if line.strip().startswith('[SessionVault]'):
                if current_role and current_content:
                    messages.append({
                        'role': current_role,
                        'content': '\n'.join(current_content).strip()
                    })
                current_content = []
                current_role = 'system'
            elif '❯' in line or '$ ' in line:
                # Command line prompt - might be user input
                if current_role and current_content:
                    messages.append({
                        'role': current_role,
                        'content': '\n'.join(current_content).strip()
                    })
                current_content = []
                current_role = 'user'
            else:
                # Content line
                current_content.append(line)
        
        # Don't forget last message
        if current_role and current_content:
            messages.append({
                'role': current_role,
                'content': '\n'.join(current_content).strip()
            })
        
        return messages
