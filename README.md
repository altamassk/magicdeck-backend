MagicDeck Backend (Free Mode) - Railway-ready
-------------------------------------------

This backend provides three main endpoints:
- POST /api/jobs/create  -> create a PPT generation job
- GET  /api/jobs/status?job_id=...  -> query job status and download URL
- GET  /api/syllabus/chapters?class=&board=&subject=  -> list chapters (from cache)

Environment variables (.env.example included):
- MAGICDECK_SECRET_KEY (required)
- HUGGINGFACE_API_KEY (recommended for free HF inference)
- MODEL_TEXT (default: phia-3-mini-instruct)
- MODEL_IMAGE (default: sdxl-lite)
- STORAGE_DIR (default: /tmp/magicdeck_ppts)

Deployment (Railway):
1. Create a GitHub repo and push this project.
2. Connect repo to Railway; Railway will detect Python and install requirements.txt.
3. Add environment variables in Railway project settings.
4. Deploy. The app listens on /api/ endpoints.

Syllabus cache:
- Place JSON files under ./storage/syllabus/ named as {BOARD}_{CLASS}_{SUBJECT}.json
- Each file structure:
  {
    "chapters": [
      { "name": "Chapter 1", "topics": ["t1","t2"] },
      ...
    ]
  }

Notes:
- This project uses HuggingFace Inference API for text and images; you must set HUGGINGFACE_API_KEY.
- The job worker runs in-process (background thread). For production, consider using Redis + Celery.