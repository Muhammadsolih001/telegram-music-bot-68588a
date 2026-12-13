import os
import logging
import requests
from typing import List, Dict, Any, Optional
from storage import Database

logger = logging.getLogger(__name__)

class MusicService:
    def __init__(self, db: Database):
        self.db = db
        self.timeout = 10
        self.retry_count = 3
        self.itunes_api_url = "https://itunes.apple.com/search"

    def search_music(self, query: str, user_id: int) -> List[Dict[str, Any]]:
        results = []
        
        try:
            results = self._search_itunes(query)
            if results:
                for track in results:
                    self.db.save_track(
                        track_id=str(track.get('id')),
                        title=track.get('title'),
                        artist=track.get('artist'),
                        file_id=track.get('file_id', ''),
                        source_url=track.get('source_url', '')
                    )
        except Exception as e:
            logger.error(f"External API search error for query '{query}': {e}")

        if not results:
            try:
                logger.info(f"Fallback to local database search for query: {query}")
                local_tracks = self.db.search_tracks(query)
                for lt in local_tracks:
                    results.append({
                        'id': lt[0],
                        'title': lt[1],
                        'artist': lt[2],
                        'file_id': lt[3],
                        'source_url': lt[4]
                    })
            except Exception as db_err:
                logger.error(f"Local database search error: {db_err}")

        try:
            self.db.add_search_history(user_id, query)
        except Exception as hist_err:
            logger.error(f"Failed to add search history for user {user_id}: {hist_err}")

        return results

    def _search_itunes(self, query: str) -> List[Dict[str, Any]]:
        params = {
            'term': query,
            'media': 'music',
            'limit': 10
        }
        
        for attempt in range(self.retry_count):
            try:
                response = requests.get(self.itunes_api_url, params=params, timeout=self.timeout)
                if response.status_code == 200:
                    data = response.json()
                    tracks = []
                    for item in data.get('results', []):
                        track_id = str(item.get('trackId', ''))
                        title = item.get('trackName', 'Unknown Title')
                        artist = item.get('artistName', 'Unknown Artist')
                        preview_url = item.get('previewUrl', '')
                        
                        tracks.append({
                            'id': track_id,
                            'title': title,
                            'artist': artist,
                            'file_id': '',
                            'source_url': preview_url
                        })
                    return tracks
            except requests.exceptions.RequestException as e:
                logger.warning(f"iTunes API request attempt {attempt + 1} failed: {e}")
                if attempt == self.retry_count - 1:
                    raise

        return []

    def get_track_by_id(self, track_id: str) -> Optional[Dict[str, Any]]:
        try:
            track = self.db.get_track(track_id)
            if track:
                return {
                    'id': track[0],
                    'title': track[1],
                    'artist': track[2],
                    'file_id': track[3],
                    'source_url': track[4]
                }
        except Exception as e:
            logger.error(f"Error fetching track by ID {track_id}: {e}")
        return None