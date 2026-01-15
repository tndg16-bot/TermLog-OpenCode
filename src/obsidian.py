"""
Obsidian REST API Connector
"""
import requests


def save_to_obsidian(file_path: str, content: str, api_key: str, 
                    endpoint: str = 'http://127.0.0.1:27123') -> bool:
    """
    Save content to Obsidian via Local REST API
    
    Args:
        file_path: Path within vault (e.g., 'Notes/file.md')
        content: Markdown content to save
        api_key: Obsidian Local REST API key
        endpoint: Obsidian REST API endpoint
    
    Returns:
        bool: True if successful
    """
    url = f'{endpoint}/vault/{file_path}'
    
    headers = {
        'Content-Type': 'text/markdown',
        'Authorization': f'Bearer {api_key}'
    }
    
    try:
        response = requests.put(url, headers=headers, data=content.encode('utf-8'))
        
        if response.status_code == 200:
            return True
        else:
            raise Exception(f'HTTP {response.status_code}: {response.text}')
    
    except Exception as e:
        print(f'Error saving to Obsidian: {e}')
        return False


def check_connection(endpoint: str = 'http://127.0.0.1:27123', 
                   api_key: str = '') -> bool:
    """
    Check if Obsidian REST API is accessible
    
    Returns:
        bool: True if connected
    """
    try:
        headers = {'Authorization': f'Bearer {api_key}'} if api_key else {}
        response = requests.get(f'{endpoint}/', headers=headers, timeout=5)
        return response.status_code == 200
    except:
        return False
