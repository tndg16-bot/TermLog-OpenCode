"""
Ollama Summarizer
"""
import requests


def generate_summary(messages: list, endpoint: str = 'http://localhost:11434', 
                   model: str = 'llama3') -> str:
    """
    Generate summary using Ollama local LLM
    
    Args:
        messages: List of {role: str, content: str} dictionaries
        endpoint: Ollama API endpoint
        model: Model name to use
    
    Returns:
        str: Generated summary
    """
    
    # Build conversation text
    conversation_text = '\n\n'.join([
        f"{msg['role'].title()}: {msg['content']}"
        for msg in messages
    ])
    
    prompt = f"""以下のターミナル会話を簡潔に要約してください。
重要なポイントを箇条書きで3-5点にまとめてください。

会話:
{conversation_text}

要約:"""
    
    try:
        response = requests.post(
            f'{endpoint}/api/generate',
            json={
                'model': model,
                'prompt': prompt,
                'stream': False
            },
            timeout=60
        )
        
        if response.status_code != 200:
            raise Exception(f'Ollama API error: {response.status_code}')
        
        data = response.json()
        return data.get('response', '').strip()
    
    except Exception as e:
        print(f'Error generating summary: {e}')
        return '(要約の生成に失敗しました)'
