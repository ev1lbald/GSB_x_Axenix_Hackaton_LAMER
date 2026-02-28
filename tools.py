from smolagents import tool
from ddgs import DDGS

@tool
def add_designer_slide(title: str, content_points: list[str]) -> str:
    """
    Добавляет в презентацию слайд с готовым красивым корпоративным дизайном.

    Args:
        title: Заголовок слайда.
        content_points: Список строк (тезисов) для размещения на слайде.
    """
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Пустой слайд

    # --- ЗДЕСЬ ВАШ КОД ДИЗАЙНА ---
    # Рисуем красивую синюю плашку для заголовка
    shape = slide.shapes.add_shape(1, Inches(0.5), Inches(0.5), Inches(9), Inches(1))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(10, 36, 99)

    # Настраиваем текст заголовка
    tf_title = shape.text_frame
    p_title = tf_title.paragraphs[0]
    p_title.text = title
    p_title.font.color.rgb = RGBColor(255, 255, 255)
    p_title.font.bold = True

    # Настраиваем блок для тезисов
    txBox = slide.shapes.add_textbox(Inches(0.5), Inches(2.0), Inches(9), Inches(4.5))
    tf_body = txBox.text_frame

    for point in content_points:
        p = tf_body.add_paragraph()
        p.text = "• " + point
        p.font.size = Pt(24)
        p.font.color.rgb = RGBColor(50, 50, 50)

    return f"Слайд '{title}' успешно создан и стилизован."


@tool
def search_images_tool(query: str, max_results: int = 5) -> str:  # Меняем str на list
    """
    Поиск изображений в интернете. Возвращает список прямых ссылок (URL).

    Args:
        query: Поисковый запрос.
        max_results: Максимальное количество ссылок в списке.
    """
    try:
        with DDGS() as ddgs:
            results = ddgs.images(query, max_results=max_results)
            if not results:
                return []  # Возвращаем пустой список, если ничего не нашли

            # Возвращаем ТОЛЬКО список строк (URL) без лишнего текста
            return [r['image'] for r in results][0]

    except Exception as e:
        print(f"Error: {e}")
        return ""