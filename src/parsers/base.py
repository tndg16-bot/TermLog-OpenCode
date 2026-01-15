"""
Base parser interface
"""
from abc import ABC, abstractmethod


class BaseParser(ABC):
    """Base class for all parsers"""
    
    @abstractmethod
    def parse(self, content: str) -> list:
        """
        Parse session content and extract messages
        
        Returns:
            list: List of {role: str, content: str} dictionaries
        """
        pass
    
    @abstractmethod
    def detect(self, content: str) -> bool:
        """
        Check if this parser can handle the given content
        
        Returns:
            bool: True if this parser is applicable
        """
        pass
