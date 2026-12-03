import json

def sample(data, ext):
    if ext == '.json':
        return data[:10] if isinstance(data, list) else data
    return {ws.title: [[c.value for c in row] for row in ws.iter_rows(max_row=min(ws.max_row, 11), max_col=min(ws.max_column, 50))] for ws in data.worksheets[:5]}

def display_sample(data, ext):
    text = json.dumps(sample(data, ext), ensure_ascii=False, indent=2, default=str)
    return text[:30000] + ('\n… (esikatselu rajattu)' if len(text) > 30000 else '')
