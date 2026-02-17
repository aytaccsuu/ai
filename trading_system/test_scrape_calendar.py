import requests
from bs4 import BeautifulSoup
import time

def test_scrape():
    url = "https://tr.investing.com/economic-calendar"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.google.com/"
    }
    
    try:
        print(f"Fetching {url}...")
        response = requests.get(url, headers=headers, timeout=15)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            # Look for table rows with class 'event' or similar
            # In Investing.com, calendar items are usually in a table with id 'economicCalendarData'
            table = soup.find('table', id='economicCalendarData')
            if table:
                rows = table.find_all('tr', class_='js-event-item')
                print(f"Found {len(rows)} events.")
                for row in rows[:5]:
                    time_cell = row.find('td', class_='time')
                    currency_cell = row.find('td', class_='flagCur')
                    impact_cell = row.find('td', class_='sentiment')
                    event_cell = row.find('td', class_='event')
                    
                    event_name = event_cell.text.strip() if event_cell else "N/A"
                    impact = len(impact_cell.find_all('i', class_='grayFullBullishIcon')) if impact_cell else 0
                    
                    print(f"- {time_cell.text if time_cell else ''} | {currency_cell.text.strip() if currency_cell else ''} | Impact: {impact} | {event_name}")
            else:
                print("Table 'economicCalendarData' not found.")
                # Maybe it's a different structure or protected by Cloudflare
                if "Cloudflare" in response.text or "Checking your browser" in response.text:
                    print("BLOCKED BY CLOUDFLARE")
        else:
            print(f"Error: {response.status_code}")
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_scrape()
