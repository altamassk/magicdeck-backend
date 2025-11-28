import os, time, uuid, threading, json, base64, requests
from typing import Dict, Any, Optional
from pathlib import Path
from .ppt_generator import PPTGenerator
from .inference import TextGenerator, ImageGenerator
from .syllabus import SyllabusManager

class JobManager:
    def __init__(self, storage_dir='/tmp/magicdeck_ppts'):
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self.storage_dir = storage_dir
        Path(storage_dir).mkdir(parents=True, exist_ok=True)
        self.generator = PPTGenerator(storage_dir=self.storage_dir)
        self.text_gen = TextGenerator()
        self.image_gen = ImageGenerator()
        self.syllabus = SyllabusManager()

    def create_job(self, mode: str, data: dict) -> str:
        job_id = 'job_' + uuid.uuid4().hex[:12]
        self.jobs[job_id] = {
            'job_id': job_id,
            'status': 'queued',
            'steps': {},
            'log': '',
            'download_url': None,
            'data': data
        }
        # start background thread
        t = threading.Thread(target=self._process_job, args=(job_id, mode, data), daemon=True)
        t.start()
        return job_id

    def update(self, job_id: str, step: str, state: str, log: Optional[str]=None):
        job = self.jobs.get(job_id)
        if not job: return
        job['steps'][step] = state
        if log:
            job['log'] = (job.get('log','') + '\n' + log).strip()

    def get_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        return self.jobs.get(job_id)

    def get_chapters(self, class_, board, subject):
        return self.syllabus.get_chapters(class_, board, subject)

    def _process_job(self, job_id: str, mode: str, data: dict):
        try:
            self.update(job_id, 'queued', 'done', 'Job queued')
            self.update(job_id, 'syllabus_check', 'pending', 'Starting syllabus verification')
            # syllabus verification (for teacher)
            if mode == 'teacher':
                cls = data.get('class'); board = data.get('board'); subject = data.get('subject'); chapter = data.get('chapter')
                topics = self.syllabus.verify_and_get_topics(cls, board, subject, chapter)
                self.update(job_id, 'syllabus_check', 'done', f'Syllabus topics: {len(topics)} found')
            else:
                topics = []
                self.update(job_id, 'syllabus_check', 'done', 'General mode, no syllabus check')

            # outline generation
            self.update(job_id, 'outline', 'running', 'Generating outline')
            outline_prompt = self._build_outline_prompt(mode, data, topics)
            outline = self.text_gen.generate_text(outline_prompt)
            self.update(job_id, 'outline', 'done', 'Outline generated')

            # slides content
            self.update(job_id, 'slides', 'running', 'Generating slide contents')
            slides_json = self.text_gen.generate_slides_from_outline(outline, data.get('slides',50))
            self.update(job_id, 'slides', 'done', f'{len(slides_json)} slides generated')

            # images
            self.update(job_id, 'images', 'running', 'Generating images (this may take time)')
            images = []
            for idx,s in enumerate(slides_json):
                prompt = s.get('image_prompt') or s.get('title') or 'educational illustration'
                try:
                    img_bytes = self.image_gen.generate_image(prompt)
                    images.append((idx,img_bytes))
                    self.update(job_id, 'images', 'running', f'Image generated for slide {idx+1}')
                except Exception as e:
                    self.update(job_id, 'images', 'running', f'Image failed for slide {idx+1}: {e}')

            self.update(job_id, 'images', 'done', 'Images generation complete')

            # infographics/charts (skipped heavy processing, generate 1 chart if numbers present)
            self.update(job_id, 'assembling', 'running', 'Assembling PPT')
            filename = self.generator.build_ppt(slides_json, images, meta={'mode':mode,'data':data})
            download_url = f'/api/files/{filename}'
            self.update(job_id, 'saving', 'done', 'PPT saved')
            self.jobs[job_id]['download_url'] = download_url
            self.jobs[job_id]['status'] = 'done'
            self.update(job_id, 'done', 'done', 'Job completed')
        except Exception as e:
            self.jobs[job_id]['status'] = 'failed'
            self.update(job_id, 'done', 'failed', f'Error: {e}')

    def _build_outline_prompt(self, mode, data, topics):
        if mode == 'teacher':
            return f"Create a detailed slide outline for class {data.get('class')} {data.get('board')} {data.get('subject')} chapter {data.get('chapter')}. Use these topics: {topics}. Keep language appropriate to class."
        else:
            return f"Create a detailed slide outline for topic: {data.get('topic')}. Related to: {data.get('related_to')}. Make {data.get('slides',50)} slides."