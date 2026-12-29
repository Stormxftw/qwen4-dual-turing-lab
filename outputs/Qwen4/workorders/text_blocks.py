def message_text(messages):
    for m in messages:
        content=m.get('content')
        if isinstance(content,list):
            if any(b.get('type')!='text' or not isinstance(b.get('text'),str) for b in content):
                raise ValueError('Only text blocks are allowed on this model')
            m['content']='\n'.join(b['text'] for b in content)
        elif content is not None and not isinstance(content,str):
            raise ValueError('Unsupported message content')
    return messages
