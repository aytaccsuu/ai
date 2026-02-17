import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('c:/Users/HP/Desktop/ai/trading_system/professional_dashboard_v2.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Add id="news-grid-container" to the news grid div
old = """html += '<div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 15px;">';
                        const newsList = data.news || [];"""

new = """html += '<div id="news-grid-container" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 15px;">';
                        const newsList = data.news || [];"""

if old in content:
    content = content.replace(old, new)
    with open('c:/Users/HP/Desktop/ai/trading_system/professional_dashboard_v2.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS: news-grid-container id added')
else:
    print('ERROR: Pattern not found')
    idx = content.find('display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr')
    print(f'Found grid at index: {idx}')
    print(repr(content[idx-50:idx+200]))
