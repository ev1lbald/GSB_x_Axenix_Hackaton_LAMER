from smolagents import tool
from ddgs import DDGS
import time


@tool
def web_search(query: str) -> str:
    """
    Performs a web search to retrieve real-time information, facts, and detailed descriptions.
    USE THIS TOOL when the user asks about current events, specific facts outside your
    knowledge cutoff, or when high precision is required for names, dates, and histories.

    Args:
        query: A specific search string. For better results, use keywords
               (e.g., 'history of coulibiac dish') rather than long questions.
    """
    print(f"🌐 Агент ищет в интернете: {query}")

    max_retries = 3
    for attempt in range(max_retries):
        try:
            with DDGS() as ddgs:
                results = ddgs.text(query, region="ru-ru", safesearch="off", max_results=5) # Increased to 5 for better context

                if not results:
                    return f"Search for '{query}' returned no results."

                # Formatting results with titles for better Agent comprehension
                found_text = "\n\n".join([f"SOURCE: {r['title']}\nCONTENT: {r['body']}" for r in results])
                print(f"✅ Успешно найдено (попытка {attempt + 1})")
                return found_text

        except Exception as e:
            print(f"⚠️ Ошибка поиска ({attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2)
            else:
                return f"Error connecting to the internet after {max_retries} attempts: {e}"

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