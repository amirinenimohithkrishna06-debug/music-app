import yt_dlp
import os
import requests

def download_audio(url, title, platform, output_dir='downloads'):
    safe_title = "".join([c for c in title if c.isalpha() or c.isdigit() or c==' ']).rstrip()
    
    if platform in ['Audius', 'Jamendo', 'JioSaavn']:
        # JioSaavn provides .m4a files, Audius provides .mp3
        ext = 'm4a' if platform == 'JioSaavn' else 'mp3'
        file_path = os.path.join(output_dir, f"{safe_title}.{ext}")
        
        try:
            headers = {'User-Agent': 'Mozilla/5.0'}
            res = requests.get(url, headers=headers, stream=True)
            res.raise_for_status()
            with open(file_path, 'wb') as f:
                for chunk in res.iter_content(chunk_size=8192):
                    if chunk: f.write(chunk)
            return True
        except Exception as e:
            print(f"Direct download error: {e}")
            return False
            
    else:
        ydl_opts = {
            'format': 'bestaudio[ext=mp3]/bestaudio[ext=m4a]/bestaudio',
            'outtmpl': os.path.join(output_dir, f"{safe_title}.%(ext)s"),
            'quiet': True,
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            return True
        except Exception as e:
            print(f"yt-dlp error: {e}")
            return False