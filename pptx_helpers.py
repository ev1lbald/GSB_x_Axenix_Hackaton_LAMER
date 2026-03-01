import os
import time
from PIL import Image, UnidentifiedImageError
import requests
from io import BytesIO
from typing import List, Optional, Any
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from ddgs import DDGS


CURRENT_TEMPLATE = "templates/Default.pptx"

def set_template(template_path: str):
    global CURRENT_TEMPLATE
    CURRENT_TEMPLATE = template_path

def create_presentation() -> Presentation:
    """
    Initializes and returns a new PowerPoint Presentation object from the current template.
    """
    return Presentation(CURRENT_TEMPLATE)


def add_title_slide(prs: Presentation, title: str, subtitle: str = "") -> None:
    """Adds a title slide to the presentation."""
    slide_layout = prs.slide_layouts[0]  # 0 is the layout for a Title Slide
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title
    if subtitle and slide.placeholders[1]:
        slide.placeholders[1].text = subtitle


def add_text_slide(prs: Presentation, title: str, content: str) -> None:
    """Adds a standard 'Title and Content' slide with paragraph text."""
    slide_layout = prs.slide_layouts[1]  # 1 is Title and Content
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title

    body_shape = slide.placeholders[1]
    tf = body_shape.text_frame
    tf.text = content


def add_bullet_slide(prs: Presentation, title: str, bullet_points: List[str]) -> None:
    """Adds a slide with a title and a list of bullet points."""
    slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title

    body_shape = slide.placeholders[1]
    tf = body_shape.text_frame

    for i, point in enumerate(bullet_points):
        if i == 0:
            tf.text = point
        else:
            p = tf.add_paragraph()
            p.text = point
            p.level = 0


def add_image_slide(prs, title: str, image_search: str) -> None:
    """Adds a slide with a title and an image centered below it."""
    slide_layout = prs.slide_layouts[5]  # 5 is Title Only
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title

    valid_image_stream = None

    # Outer loop: Try DDGS search up to 10 times if it fails to connect
    for attempt in range(10):
        try:
            with DDGS() as ddgs:
                # Fetch up to 3 results so we have fallbacks
                results = ddgs.images(image_search, max_results=3)
                if results:
                    for result in results:
                        img_url = result['image']
                        print(f"Пробую скачать: {img_url}")

                        try:
                            # Added a modern User-Agent and a slightly longer timeout
                            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                            res = requests.get(img_url, timeout=10, headers=headers)
                            content_type = res.headers.get('Content-Type', '')

                            # Ensure it's a 200 OK AND the server says it's an image
                            if res.status_code == 200 and 'image' in content_type:
                                temp_stream = BytesIO(res.content)

                                # Validate that the image isn't corrupt HTML using PIL
                                img = Image.open(temp_stream)
                                img.load()

                                # Reset the stream pointer to the beginning for python-pptx!
                                temp_stream.seek(0)
                                valid_image_stream = temp_stream
                                break  # Success! Break the inner loop

                        except (UnidentifiedImageError, requests.exceptions.RequestException):
                            # Not a valid image or connection failed, try the next URL in results
                            continue

                if valid_image_stream:
                    break  # Success! Break the outer loop

        except Exception as e:
            # Catch DDGS rate limits or network issues
            print(f"Попытка {attempt + 1} не удалась: {e}")
            continue

    # Finally, add the image to the slide (if we successfully found one)
    if valid_image_stream:
        try:
            slide_width = prs.slide_width
            slide_height = prs.slide_height

            slide.shapes.add_picture(valid_image_stream, Inches(1), Inches(2), width=slide_width//1.5, height=slide_height//1.5)
            print(f"Успешно добавлено изображение для: {title}")
        except Exception as e:
            print(f"Ошибка python-pptx при добавлении {title}: {e}")
    else:
        print(f"ВНИМАНИЕ: Не удалось найти и загрузить изображение для '{title}'.")




def add_code_slide(prs: Presentation, title: str, code_snippet: str) -> None:
    """
    Adds a slide specifically styled for code snippets.
    Uses a dark background with a light monospace font.
    """
    slide_layout = prs.slide_layouts[5]  # Title Only
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title

    # Define dimensions for the code block
    left, top = Inches(0.5), Inches(1.5)
    width, height = Inches(9), Inches(5.5)

    # Add text box and style the background
    txBox = slide.shapes.add_textbox(left, top, width, height)
    txBox.fill.solid()
    txBox.fill.fore_color.rgb = RGBColor(30, 30, 30)  # Dark Grey/Black

    # Style the text
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = code_snippet
    p.font.name = 'Courier New'
    p.font.color.rgb = RGBColor(230, 230, 230)  # Off-White
    p.font.size = Pt(14)


def add_two_column_slide(prs: Presentation, title: str, left_bullets: List[str], right_bullets: List[str]) -> None:
    """
    Adds a side-by-side comparison slide using the 'Two Content' layout.
    Great for Pros/Cons, Before/After, or Architecture comparisons.
    """
    slide_layout = prs.slide_layouts[3]  # 3 is Two Content
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title

    # Helper function to populate columns
    def populate_column(placeholder, bullets):
        tf = placeholder.text_frame
        for i, point in enumerate(bullets):
            if i == 0:
                tf.text = point
            else:
                p = tf.add_paragraph()
                p.text = point

    # Left Column
    populate_column(slide.placeholders[1], left_bullets)
    # Right Column
    populate_column(slide.placeholders[2], right_bullets)


def add_table_slide(prs: Presentation, title: str, headers: List[str], data: List[List[Any]]) -> None:
    """
    Adds a slide with a structured data table.

    Args:
        headers: List of column header names.
        data: List of rows, where each row is a list of cell values.
    """
    slide_layout = prs.slide_layouts[5]  # Title Only
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title

    rows = len(data) + 1
    cols = len(headers)
    left, top = Inches(0.5), Inches(1.5)
    width, height = Inches(9), Inches(0.8)  # Height adjusts automatically based on content

    shape = slide.shapes.add_table(rows, cols, left, top, width, height)
    table = shape.table

    # Set headers
    for col_idx, header in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.text = str(header)
        # Bold the headers
        cell.text_frame.paragraphs[0].font.bold = True

    # Set data
    for row_idx, row_data in enumerate(data):
        for col_idx, cell_value in enumerate(row_data):
            table.cell(row_idx + 1, col_idx).text = str(cell_value)


def add_bar_chart_slide(prs: Presentation, title: str, categories: List[str], series_name: str,
                        values: List[float]) -> None:
    """
    Adds a slide with a basic column chart to visualize metrics or benchmarks.
    """
    slide_layout = prs.slide_layouts[5]  # Title Only
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title

    chart_data = CategoryChartData()
    chart_data.categories = categories
    chart_data.add_series(series_name, values)

    x, y, cx, cy = Inches(1), Inches(1.5), Inches(8), Inches(5)
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, x, y, cx, cy, chart_data
    ).chart

    # Enable data labels on the chart
    chart.plots[0].has_data_labels = True
    chart.plots[0].data_labels.show_value = True


def save_presentation(prs: Presentation, filename: str) -> str:
    """Saves the presentation to a file."""
    if not filename.endswith(".pptx"):
        filename += ".pptx"
    prs.save(filename)
    return os.path.abspath(filename)