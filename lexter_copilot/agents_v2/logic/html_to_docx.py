import base64
from io import BytesIO
from typing import Any, Dict, Optional

from bs4 import BeautifulSoup, Tag
from docx import Document
from docx.enum.section import WD_ORIENTATION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph
from PIL import Image

from lexter_copilot.core.app_logger import logger

PAGE_BREAK = '<div class="page-break" style="page-break-after: always; position: absolute; background-color: #f1f1f1; width: 100%; height: 10px; left: 0; user-select: none; pointer-events: none;"></div><br>'


class DocxStyles:
    ALIGNMENTS = {
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
        "left": WD_ALIGN_PARAGRAPH.LEFT,
    }


class DocxOptions:
    def __init__(self, orientation: str = "portrait", creator: str = "Lexter", lang: str = "pt_BR", font: str = "Arial", font_size: int = 24):
        self.orientation = orientation
        self.creator = creator
        self.lang = lang
        self.font = font
        self.font_size = font_size


class DocxConverter:
    def __init__(self, options: Optional[DocxOptions] = None):
        self.options = options or DocxOptions()
        self.doc = Document()
        self._setup_document()

    def _setup_document(self):
        self.doc.core_properties.author = self.options.creator
        self.doc.core_properties.language = self.options.lang

        style = self.doc.styles["Normal"]
        style.font.name = self.options.font
        style.font.size = Pt(self.options.font_size / 2)

        if self.options.orientation == "landscape":
            self.doc.sections[0].orientation = WD_ORIENTATION.LANDSCAPE

    @staticmethod
    def get_style_dict(style_str: str) -> Dict[str, str]:
        if not style_str:
            return {}
        return dict(item.split(":") for item in style_str.lower().split(";") if ":" in item)

    def apply_styles(self, target: Any, styles: Dict[str, str]) -> None:
        if hasattr(target, "alignment"):
            text_align = styles.get("text-align", "").strip()
            if text_align in DocxStyles.ALIGNMENTS:
                target.alignment = DocxStyles.ALIGNMENTS[text_align]

        if "font-size" in styles:
            size = styles["font-size"].strip()
            if "pt" in size:
                try:
                    target.font.size = Pt(float(size.replace("pt", "")))
                except (ValueError, AttributeError):
                    pass

        if "font-family" in styles:
            font = styles["font-family"].strip().strip("'\"")
            target.font.name = font

    def process_image(self, img: Tag) -> None:
        try:
            _, img_str = img["src"].split(";base64,")
            img_data = base64.b64decode(img_str)

            img_temp = BytesIO(img_data)
            image = Image.open(img_temp)

            temp_buffer = BytesIO()
            image.save(temp_buffer, format=image.format)
            temp_buffer.seek(0)

            width = Inches(6)
            if img.get("width"):
                try:
                    width = Inches(float(img["width"].replace("px", "")) / 96)
                except (ValueError, TypeError):
                    pass

            self.doc.add_picture(temp_buffer, width=width)
        except Exception as e:
            logger.error(f"Error processing image: {str(e)}")

    def process_text_content(self, element: Tag, paragraph: Paragraph) -> None:
        for content in element.contents:
            if isinstance(content, str):
                run = paragraph.add_run(content)
            elif content.name in ["strong", "b"]:
                run = paragraph.add_run(content.get_text())
                run.bold = True
            elif content.name in ["em", "i"]:
                run = paragraph.add_run(content.get_text())
                run.italic = True
            elif content.name == "u":
                run = paragraph.add_run(content.get_text())
                run.underline = True
            elif content.name == "span":
                run = paragraph.add_run(content.get_text())
                styles = self.get_style_dict(content.get("style", ""))
                if "text-transform" in styles and "uppercase" in styles["text-transform"]:
                    run.text = run.text.upper()
                if content.find("strong"):
                    run.bold = True
            elif content.name == "br":
                paragraph.add_run("\n")
            else:
                run = paragraph.add_run(content.get_text())

            if hasattr(content, "get") and content.get("style"):
                self.apply_styles(run, self.get_style_dict(content["style"]))

    def process_element(self, element: Tag) -> None:
        if element.get("class") and "page-break" in element.get("class"):
            self.doc.add_page_break()
            return

        if not element.get_text(strip=True) and not element.find("img"):
            return

        if element.name.startswith("h"):
            heading = self.doc.add_heading(element.get_text(strip=True), level=int(element.name[1]))
            if element.get("style"):
                self.apply_styles(heading, self.get_style_dict(element["style"]))
            return

        paragraph = self.doc.add_paragraph()

        if element.get("style"):
            self.apply_styles(paragraph, self.get_style_dict(element["style"]))

        img = element.find("img")
        if img and "src" in img.attrs and img["src"].startswith("data:image"):
            self.process_image(img)
            return

        self.process_text_content(element, paragraph)


def html_to_docx(html_content: str, options: Optional[DocxOptions] = None) -> BytesIO:
    """Convert HTML content to a Microsoft Word document (.docx)"""
    converter = DocxConverter(options)
    soup = BeautifulSoup(html_content, "html.parser")

    all_elements = soup.find_all(["p", "h1", "h2", "h3", "h4", "h5", "h6", "div", "table"])
    logger.info(f"Found {len(all_elements)} elements")

    for element in all_elements:
        converter.process_element(element)

    doc_buffer = BytesIO()
    converter.doc.save(doc_buffer)
    doc_buffer.seek(0)
    return doc_buffer


if __name__ == "__main__":
    from pathlib import Path

    file_path = Path("/workspaces/lexter-copilot-api/assets/document.html")
    html_content = file_path.read_text()
    docx_buffer = html_to_docx(html_content)
    docx_buffer.seek(0)
    with open("output.docx", "wb") as output_file:
        output_file.write(docx_buffer.getvalue())
