from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from io import BytesIO
from pathlib import Path
import os, uuid

class PPTGenerator:
    def __init__(self, storage_dir='/tmp/magicdeck_ppts'):
        self.storage_dir = storage_dir
        Path(storage_dir).mkdir(parents=True, exist_ok=True)

    def build_ppt(self, slides, images, meta=None):
        prs = Presentation()
        prs.slide_height = Inches(6)
        prs.slide_width = Inches(10)

        # create title slide
        title_slide_layout = prs.slide_layouts[0]
        slide = prs.slides.add_slide(title_slide_layout)
        title = slide.shapes.title
        title.text = meta.get('data',{}).get('topic','MagicDeck Presentation') if meta else 'MagicDeck Presentation'
        subtitle = slide.placeholders[1]
        subtitle.text = 'Generated with MagicDeck (Free Mode)'

        # map images by idx
        img_map = {i:img for i,img in images}

        for i,s in enumerate(slides):
            layout = prs.slide_layouts[1] if len(prs.slide_layouts)>1 else prs.slide_layouts[0]
            sl = prs.slides.add_slide(layout)
            title = sl.shapes.title
            title.text = s.get('title','Slide '+str(i+1))
            # bullets
            body = None
            if sl.placeholders and len(sl.placeholders)>1:
                body = sl.placeholders[1].text_frame
            if body and s.get('bullets'):
                body.clear()
                for b in s.get('bullets'):
                    p = body.add_paragraph()
                    p.text = b
                    p.level = 0
            # add image if present
            if i in img_map:
                img_bytes = img_map[i]
                img_path = Path(self.storage_dir)/f'{uuid.uuid4().hex}.png'
                with open(img_path,'wb') as f:
                    f.write(img_bytes)
                left = Inches(6); top = Inches(1); height = Inches(3.5)
                sl.shapes.add_picture(str(img_path), left, top, height=height)

        filename = f'magicdeck_{uuid.uuid4().hex[:10]}.pptx'
        outpath = Path(self.storage_dir)/filename
        prs.save(str(outpath))
        return filename