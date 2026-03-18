import os
# # WE BROUGHT THIS BACK FOR PC TESTING! (We will remove it later when we build the Android app)
# os.environ['KIVY_AUDIO'] = 'ffpyplayer'

import urllib.request
opener = urllib.request.build_opener()
opener.addheaders = [('User-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')]
urllib.request.install_opener(opener)

import time
import json
import threading
import yt_dlp
import requests
from kivymd.app import MDApp
from kivy.lang import Builder
from kivy.clock import Clock
from kivymd.uix.list import TwoLineListItem, OneLineListItem, TwoLineAvatarIconListItem
from kivy.properties import StringProperty
from kivymd.uix.behaviors import HoverBehavior
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton
from kivy.core.text import LabelBase

from modules.player import MusicPlayer
from modules.search import search_song
from modules.downloader import download_audio

class SongListItem(TwoLineAvatarIconListItem, HoverBehavior):
    video_url = StringProperty()
    thumb_url = StringProperty()
    platform = StringProperty()

class MusicApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.player = MusicPlayer()
        self.current_stream_id = "" 
        self.current_song_data = None 
        self.dialog = None 
        
        if not os.path.exists('downloads'): os.makedirs('downloads')
        self.favorites = self.load_favorites_data()
        self.users_db = self.load_users()

    def build(self):
        # 1. Force the ultra-modern Material Design 3 UI Engine
        self.theme_cls.material_style = "M3"
        
        # 2. Apply Deep Dark Mode and the Spotify-Green primary color
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Green"
        
        return Builder.load_file('ui/main.kv')

    def on_start(self):
        for f in os.listdir('downloads'):
            if f.startswith('temp_stream'):
                try: os.remove(os.path.join('downloads', f))
                except: pass
        Clock.schedule_interval(self.update_timeline, 1)

    # --- THE NEW CRASH-PROOF MESSAGE SYSTEM ---
    def show_message(self, text, title="Notice"):
        if not self.dialog:
            self.dialog = MDDialog(
                title=title,
                text=text,
                buttons=[
                    MDFlatButton(
                        text="OK",
                        theme_text_color="Custom",
                        text_color=self.theme_cls.primary_color,
                        on_release=lambda x: self.dialog.dismiss()
                    )
                ],
            )
        else:
            self.dialog.title = title
            self.dialog.text = text
        self.dialog.open()

    # --- AUTHENTICATION LOGIC ---
    def load_users(self):
        if os.path.exists('users.json'):
            try:
                with open('users.json', 'r') as f: return json.load(f)
            except: return {}
        return {}

    def save_users(self):
        with open('users.json', 'w') as f:
            json.dump(self.users_db, f)

    def do_login(self, email, password):
        email = email.strip()
        if not email or not password:
            self.show_message("Please fill in all fields.", "Login Error")
            return

        if email in self.users_db and self.users_db[email]['password'] == password:
            self.root.current = 'main_app_screen'
            self.root.ids.login_email.text = ""
            self.root.ids.login_password.text = ""
        else:
            self.show_message("Invalid Email or Password. Please try again or Sign Up.", "Login Failed")

    def do_signup(self, email, password, confirm_password):
        email = email.strip()
        if not email or not password or not confirm_password:
            self.show_message("Please fill in all fields.", "Signup Error")
            return

        if password != confirm_password:
            self.show_message("Passwords do not match!", "Signup Error")
            return

        if email in self.users_db:
            self.show_message("An account with this email already exists.", "Signup Error")
            return

        self.users_db[email] = {'password': password}
        self.save_users()
        
        self.show_message("Account created successfully! You can now log in.", "Welcome!")
        self.root.current = 'login_screen'
        
        self.root.ids.signup_email.text = ""
        self.root.ids.signup_password.text = ""
        self.root.ids.signup_confirm.text = ""

    def do_reset_password(self, email, new_password):
        email = email.strip()
        if not email or not new_password:
            self.show_message("Please fill in all fields.", "Reset Error")
            return

        if email not in self.users_db:
            self.show_message("No account found with that email address.", "Reset Error")
            return

        self.users_db[email]['password'] = new_password
        self.save_users()
        
        self.show_message("Your password has been successfully reset!", "Success")
        self.root.current = 'login_screen'
        
        self.root.ids.forgot_email.text = ""
        self.root.ids.forgot_new_password.text = ""

    def logout(self):
        self.stop_playback()
        self.root.current = 'login_screen'

    # --- PLAYBACK CONTROLS ---
    def toggle_playback(self):
        if not self.player.sound: return
        self.player.toggle_play_pause()
        if self.player.is_paused:
            self.root.ids.play_pause_btn.icon = "play-circle"
        else:
            self.root.ids.play_pause_btn.icon = "pause-circle"

    def stop_playback(self):
        self.player.stop()
        self.root.ids.current_song_label.text = "Stopped"
        self.root.ids.current_artist_label.text = ""
        self.root.ids.play_pause_btn.icon = "play-circle"
        self.root.ids.progress_slider.value = 0
        self.root.ids.time_current.text = "0:00"

    # --- TIMELINE ---
    def format_time(self, seconds):
        if not seconds: return "0:00"
        m, s = divmod(int(seconds), 60)
        return f"{m}:{s:02d}"

    def update_timeline(self, dt):
        if self.player.sound:
            if self.player.sound.state == 'play':
                current_pos = self.player.sound.get_pos()
                length = self.player.sound.length
                if length > 0:
                    self.root.ids.progress_slider.max = length
                    self.root.ids.progress_slider.value = current_pos
                    self.root.ids.time_current.text = self.format_time(current_pos)
                    self.root.ids.time_total.text = self.format_time(length)
            elif not self.player.is_paused:
                self.root.ids.play_pause_btn.icon = "play-circle"
                self.root.ids.progress_slider.value = 0
                self.root.ids.time_current.text = "0:00"

    def seek_song(self, value):
        if self.player.sound:
            self.player.sound.seek(value)

    # --- FAVORITES LOGIC ---
    def load_favorites_data(self):
        if os.path.exists('favorites.json'):
            try:
                with open('favorites.json', 'r') as f: return json.load(f)
            except: return []
        return []

    def save_favorites_data(self):
        with open('favorites.json', 'w') as f:
            json.dump(self.favorites, f)

    def toggle_favorite(self):
        if not self.current_song_data: return
        
        urls = [song['url'] for song in self.favorites]
        current_url = self.current_song_data['url']
        
        if current_url in urls:
            self.favorites = [s for s in self.favorites if s['url'] != current_url]
            self.root.ids.favorite_btn.icon = "heart-outline"
            self.root.ids.favorite_btn.text_color = [1, 1, 1, 1]
        else:
            self.favorites.append(self.current_song_data)
            self.root.ids.favorite_btn.icon = "heart"
            self.root.ids.favorite_btn.text_color = [0.1, 0.8, 0.4, 1]
            
        self.save_favorites_data()
        
        if self.root.ids.app_sm.current == 'favorites_screen':
            self.load_favorites_ui()

    def check_is_favorite(self, url):
        urls = [song['url'] for song in self.favorites]
        if url in urls:
            self.root.ids.favorite_btn.icon = "heart"
            self.root.ids.favorite_btn.text_color = [0.1, 0.8, 0.4, 1]
        else:
            self.root.ids.favorite_btn.icon = "heart-outline"
            self.root.ids.favorite_btn.text_color = [1, 1, 1, 1]

    def load_favorites_ui(self):
        self.root.ids.favorites_list.clear_widgets()
        if not self.favorites:
            self.root.ids.favorites_list.add_widget(OneLineListItem(text="No favorites yet. Click the heart!"))
            return

        for song in reversed(self.favorites):
            item = SongListItem(
                text=song['title'], 
                secondary_text=f"{song['artist']} • {song['platform']}",
                video_url=song['url'],
                thumb_url=song['thumb'],
                platform=song['platform'],
                on_release=lambda x, url=song['url'], t=song['title'], a=song['artist'], img=song['thumb'], p=song['platform']: self.start_stream(url, t, a, img, p) 
            )
            self.root.ids.favorites_list.add_widget(item)

    # --- SEARCH & PLAYLIST LOGIC ---
    def open_playlist(self, query, title):
        self.root.ids.search_input.text = query
        self.root.ids.search_header.text = title
        self.root.ids.app_sm.current = 'search_screen'
        self.do_search()

    def do_search(self):
        query = self.root.ids.search_input.text
        if not query: return 
        
        self.root.ids.search_results_list.clear_widgets()
        self.root.ids.search_results_list.add_widget(
            TwoLineListItem(text="Fetching tracks...", secondary_text="Please wait")
        )
        threading.Thread(target=self._search_thread, args=(query,), daemon=True).start()

    def _search_thread(self, query):
        results = search_song(query)
        Clock.schedule_once(lambda dt: self._display_results(results))

    def _display_results(self, results):
        self.root.ids.search_results_list.clear_widgets()
        if not results:
            self.root.ids.search_results_list.add_widget(TwoLineListItem(text="No results found", secondary_text="Try a different artist"))
            return

        for song in results:
            title = song.get('title', 'Unknown Title')
            artist = song.get('artist', 'Unknown Artist')
            platform = song.get('platform', 'Unknown')
            thumb = song.get('thumb')
            video_url = song.get('url')
            
            if video_url:
                item = SongListItem(
                    text=title, 
                    secondary_text=f"{artist} • {platform}",
                    video_url=video_url,
                    thumb_url=thumb,
                    platform=platform,
                    on_release=lambda x, url=video_url, t=title, a=artist, img=thumb, p=platform: self.start_stream(url, t, a, img, p) 
                )
                self.root.ids.search_results_list.add_widget(item)

    # --- STREAMING ---
    def start_stream(self, video_url, title, artist, thumb_url, platform):
        self.player.stop()
        
        self.current_stream_id = str(time.time())
        session_id = self.current_stream_id 
        
        self.current_song_data = {'title': title, 'artist': artist, 'url': video_url, 'thumb': thumb_url, 'platform': platform}
        self.check_is_favorite(video_url)
        
        self.root.ids.current_song_label.text = title
        self.root.ids.current_artist_label.text = f"Loading..."
        self.root.ids.player_album_art.source = thumb_url
        
        self.root.ids.play_pause_btn.icon = "play-circle" 
        self.root.ids.progress_slider.value = 0
        self.root.ids.time_current.text = "0:00"
        self.root.ids.time_total.text = "0:00"
        
        threading.Thread(target=self._stream_thread, args=(video_url, title, artist, session_id, platform), daemon=True).start()

    def _stream_thread(self, video_url, title, artist, session_id, platform):
        ext = 'm4a' if platform == 'JioSaavn' else 'mp3'
        temp_path = os.path.join('downloads', f'temp_stream_{session_id}.{ext}')

        try:
            if platform in ['Audius', 'Jamendo', 'JioSaavn']:
                headers = {'User-Agent': 'Mozilla/5.0'}
                res = requests.get(video_url, headers=headers, stream=True, timeout=10)
                res.raise_for_status()
                with open(temp_path, 'wb') as f:
                    for chunk in res.iter_content(8192): 
                        if self.current_stream_id != session_id: return 
                        f.write(chunk)
            else:
                ydl_opts = {'format': 'bestaudio[ext=mp3]/bestaudio[ext=m4a]/bestaudio', 'outtmpl': temp_path, 'quiet': True}
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    if self.current_stream_id != session_id: return
                    ydl.download([video_url])
            
            if self.current_stream_id == session_id:
                Clock.schedule_once(lambda dt: self._play_stream(temp_path, artist))
                
        except Exception as e:
            if self.current_stream_id == session_id:
                Clock.schedule_once(lambda dt: self._set_artist_label("Preview Failed"))

    def _play_stream(self, filepath, artist):
        if os.path.exists(filepath):
            try:
                self.player.load_and_play(filepath)
                self.root.ids.current_artist_label.text = artist
                self.root.ids.play_pause_btn.icon = "pause-circle"
            except: self.root.ids.current_artist_label.text = "Error decoding audio"
        else:
            self.root.ids.current_artist_label.text = "File not found"

    def _set_artist_label(self, text):
        self.root.ids.current_artist_label.text = text

    # --- DOWNLOAD & LIBRARY ---
    def start_download(self, url, title, platform):
        threading.Thread(target=self._download_thread, args=(url, title, platform), daemon=True).start()

    def _download_thread(self, url, title, platform):
        success = download_audio(url, title, platform)
        if success: Clock.schedule_once(lambda dt: self.load_library())

    def load_library(self):
        self.root.ids.library_list.clear_widgets()
        songs = [f for f in os.listdir('downloads') if f.endswith(('.m4a', '.mp3', '.webm', '.ogg', '.wav')) and not f.startswith('temp_stream')]
        
        if not songs:
            self.root.ids.library_list.add_widget(OneLineListItem(text="No offline songs yet."))
            return

        for song in songs:
            item = OneLineListItem(text=song, on_release=lambda x, s=song: self.play_song(s))
            self.root.ids.library_list.add_widget(item)

    def play_song(self, filename):
        self.player.stop() 
        filepath = os.path.join('downloads', filename)
        try:
            self.player.load_and_play(filepath)
            self.root.ids.current_song_label.text = filename
            self.root.ids.current_artist_label.text = "Local Library"
            self.root.ids.player_album_art.source = "https://raw.githubusercontent.com/kivymd/KivyMD/master/kivymd/images/logo/kivymd-icon-256.png"
            
            self.root.ids.play_pause_btn.icon = "pause-circle"
            self.current_song_data = None
            self.root.ids.favorite_btn.icon = "heart-outline"
            self.root.ids.favorite_btn.text_color = [1, 1, 1, 1]
        except: pass

if __name__ == '__main__':
    # NOTE: If you downloaded custom .ttf fonts, uncomment the line below to use them!
    # LabelBase.register(name="Roboto", fn_regular="Poppins-Regular.ttf", fn_bold="Poppins-Bold.ttf")
    MusicApp().run()