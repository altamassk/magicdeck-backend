import os, json, re
from pathlib import Path
from rapidfuzz import process, fuzz

class SyllabusManager:
    def __init__(self):
        self.cache_dir = Path(os.environ.get('SYLLABUS_CACHE','./storage/syllabus'))
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get_chapters(self, class_, board, subject):
        # try to load file: storage/syllabus/{board}_{class}_{subject}.json
        fname = f"{board}_{class_}_{subject}.json"
        path = self.cache_dir / fname
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding='utf-8'))
                return data.get('chapters', [])
            except Exception:
                return []
        return []

    def verify_and_get_topics(self, class_, board, subject, chapter):
        # load chapter topics from cache if exists; else return []
        fname = f"{board}_{class_}_{subject}.json"
        path = self.cache_dir / fname
        if not path.exists():
            return []
        data = json.loads(path.read_text(encoding='utf-8'))
        chapters = data.get('chapters',[])
        # fuzzy-match chapter name to canonical
        names = [c.get('name') for c in chapters]
        match = process.extractOne(chapter, names, scorer=fuzz.token_sort_ratio)
        if not match: return []
        best = match[0]
        for c in chapters:
            if c.get('name')==best:
                return c.get('topics', [])
        return []