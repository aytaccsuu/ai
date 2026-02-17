import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('c:/Users/HP/Desktop/ai/trading_system/professional_dashboard_v2.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = """        setInterval(updateDashboard, 3000);  // 3 seconds (reduced load)
        setInterval(updateTop100, 8000);  // 8 seconds (less aggressive)
        setInterval(updateSentiment, 30000);  // 30 seconds (unchanged)"""

new = """        setInterval(updateDashboard, 3000);  // 3 seconds (reduced load)
        setInterval(updateTop100, 8000);  // 8 seconds (less aggressive)
        setInterval(updateSentiment, 30000);  // 30 seconds (unchanged)

        // Dedicated news refresh every 3 minutes
        function updateNewsSection() {
            fetch('/api/news')
                .then(r => r.json())
                .then(data => {
                    const newsContainer = document.getElementById('news-grid-container');
                    if (!newsContainer) return;
                    const newsList = data.news || [];
                    if (newsList.length === 0) return;
                    let html = '';
                    newsList.forEach(function(n) {
                        let timeStr = '';
                        try {
                            const pubDate = n.published_at || n.published || '';
                            if (pubDate) {
                                const d = new Date(pubDate);
                                if (!isNaN(d.getTime())) {
                                    timeStr = d.toLocaleString('tr-TR', {month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit'});
                                }
                            }
                        } catch(e2) {}
                        const catColor = (n.category === 'CRYPTO') ? 'var(--accent-yellow)' : (n.category === 'ECONOMY') ? 'var(--accent-blue)' : 'var(--text-secondary)';
                        const titleHtml = n.url ? '<a href="' + n.url + '" target="_blank" style="color:var(--text-primary);text-decoration:none;">' + (n.title || '') + '</a>' : (n.title || '');
                        html += '<div style="background:rgba(255,255,255,0.03);border-radius:6px;padding:10px;border:1px solid var(--border-primary);">'
                             + '<div style="font-size:12px;font-weight:500;line-height:1.4;margin-bottom:6px;">' + titleHtml + '</div>'
                             + '<div style="display:flex;justify-content:space-between;font-size:10px;color:var(--text-secondary);align-items:center;">'
                             + '<span style="background:var(--bg-hover);padding:2px 6px;border-radius:4px;font-weight:600;color:' + catColor + ';">' + (n.source || n.category || 'HABER') + '</span>'
                             + '<span>' + timeStr + '</span></div></div>';
                    });
                    newsContainer.innerHTML = html;
                })
                .catch(function() {});
        }
        updateNewsSection();
        setInterval(updateNewsSection, 180000);  // Every 3 minutes"""

if old in content:
    content = content.replace(old, new)
    with open('c:/Users/HP/Desktop/ai/trading_system/professional_dashboard_v2.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('SUCCESS: updateNewsSection added')
else:
    print('ERROR: Pattern not found')
    # check what's there
    idx = content.find('setInterval(updateDashboard')
    print('Found at:', idx)
    print(repr(content[idx:idx+200]))
