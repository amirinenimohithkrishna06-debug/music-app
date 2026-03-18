import yt_dlp
import requests
import concurrent.futures

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
FALLBACK_IMG = 'https://raw.githubusercontent.com/kivymd/KivyMD/master/kivymd/images/logo/kivymd-icon-256.png'

# --- THE JIOSAAVN ENGINE (King of Indian/Telugu Music) ---
def search_jiosaavn(query, limit=10):
    results = []
    try:
        url = f"https://saavn.sumit.co/api/search/songs?query={query}&limit={limit}"
        res = requests.get(url, headers=HEADERS, timeout=5).json()
        
        if res.get('success') and res.get('data') and res['data'].get('results'):
            for track in res['data']['results']:
                title = track.get('name', 'Unknown Title').replace('&quot;', '"')
                
                artist = "Unknown Artist"
                if track.get('artists') and track['artists'].get('primary'):
                    artist = track['artists']['primary'][0].get('name', 'Unknown Artist').replace('&quot;', '"')
                
                thumb = FALLBACK_IMG
                if track.get('image') and len(track['image']) > 0:
                    thumb = track['image'][-1].get('url', FALLBACK_IMG)
                    
                download_url = None
                if track.get('downloadUrl') and len(track['downloadUrl']) > 0:
                    download_url = track['downloadUrl'][-1].get('url')
                
                if download_url:
                    results.append({
                        'title': title,
                        'artist': artist,
                        'url': download_url,
                        'thumb': thumb,
                        'platform': 'JioSaavn'
                    })
    except Exception as e: print(f"JioSaavn Error: {e}")
    return results

# --- SOUNDCLOUD ---
def search_soundcloud(query, limit=5):
    ydl_opts = {'format': 'bestaudio/best', 'extract_flat': True, 'quiet': True}
    results = []
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            res = ydl.extract_info(f"scsearch{limit}:{query}", download=False)
            for entry in res.get('entries', []):
                thumb = FALLBACK_IMG
                if entry.get('thumbnails'): thumb = entry['thumbnails'][0]['url']
                elif entry.get('thumbnail'): thumb = entry['thumbnail']

                results.append({
                    'title': entry.get('title', 'Unknown Title'),
                    'artist': entry.get('uploader', 'Unknown Artist'),
                    'url': entry.get('url'),
                    'thumb': thumb,
                    'platform': 'SoundCloud'
                })
    except: pass
    return results

# --- AUDIUS ---
def search_audius(query, limit=5):
    results = []
    try:
        url = f"https://api.audius.co/v1/tracks/search?query={query}&app_name=PremiumMusicApp"
        res = requests.get(url, headers=HEADERS, timeout=5).json()
        for track in res.get('data', [])[:limit]:
            artwork = track.get('artwork')
            thumb = artwork['150x150'] if artwork and '150x150' in artwork else FALLBACK_IMG
            results.append({
                'title': track.get('title', 'Unknown Title'),
                'artist': track.get('user', {}).get('name', 'Unknown Artist'),
                'url': f"https://api.audius.co/v1/tracks/{track['id']}/stream?app_name=PremiumMusicApp",
                'thumb': thumb,
                'platform': 'Audius'
            })
    except: pass
    return results

def search_song(query):
    """Fires all search engines simultaneously!"""
    combined_results = []
    
    with concurrent.futures.ThreadPoolExecutor() as executor:
        f1 = executor.submit(search_jiosaavn, query)
        f2 = executor.submit(search_soundcloud, query)
        f3 = executor.submit(search_audius, query)
        
        combined_results.extend(f1.result())
        combined_results.extend(f2.result())
        combined_results.extend(f3.result())
        
    return combined_results