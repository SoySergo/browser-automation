"""
Selectors for Idealista.com
Last updated: 2025-11-01 (обновлено по task.md)

This file contains CSS selectors for interacting with Idealista.com.
Based on actual task specification from docs/tasks/task/task.md

IMPORTANT: Selectors may change if Idealista updates their HTML structure.
If selectors stop working, re-inspect the website and update this file.
"""

# ============================================================================
# SEARCH PAGE SELECTORS (из task.md)
# ============================================================================

# Cookie consent banner
COOKIE_ACCEPT_BUTTON = '#didomi-notice-agree-button'
COOKIE_BANNER = '#didomi-host'

# Поле поиска города на главной странице
# Согласно task.md: //*[@id="campoBus"]
SEARCH_INPUT_SELECTOR = '#campoBus'
# Alternative selectors:
SEARCH_INPUT_XPATH = '//*[@id="campoBus"]'

# ============================================================================
# SEARCH RESULTS PAGE SELECTORS (из task.md)
# ============================================================================

# Кнопка "Ver las X viviendas" для отображения полного списка
# Согласно task.md: //*[@id="showAllLink"]
# HTML: <a id="showAllLink" class="show-all-link btn action" href="/venta-viviendas/barcelona-barcelona/">
SHOW_ALL_LINK_SELECTOR = '#showAllLink'
# Alternative selectors:
SHOW_ALL_LINK_XPATH = '//*[@id="showAllLink"]'
SHOW_ALL_LINK_CLASS = 'a.show-all-link'

# ============================================================================
# PROPERTY LIST SELECTORS (из task.md)
# ============================================================================

# Первый объект недвижимости в списке
# ВАЖНО: Нужно кликать именно на ссылку объекта, а не на агента!
# Обычно ссылка на объект имеет класс item-link или находится в определенном div
FIRST_PROPERTY_LINK_SELECTOR = 'article:first-of-type a.item-link'
# Alternative selectors (более специфичные):
FIRST_PROPERTY_TITLE_LINK = 'article:first-of-type div.item-info-container a[href*="/inmueble/"]'
FIRST_PROPERTY_IMG_LINK = 'article:first-of-type div.item-multimedia a'
FIRST_PROPERTY_HREF_PATTERN = 'article:first-of-type a[href*="/inmueble/"]'
# Fallback - старый селектор:
FIRST_PROPERTY_XPATH = '/html/body/div[2]/div/div/main/section[1]/article[1]/div[1]/a'

# ============================================================================
# PROPERTY PAGE SELECTORS
# ============================================================================

# Indicator that we're on a property detail page
# Проверяем что страница объекта загрузилась
PROPERTY_PAGE_INDICATOR = 'div.main-info'
# Alternative selectors:
# PROPERTY_PAGE_INDICATOR = 'h1[class*="title"]'
# PROPERTY_PAGE_INDICATOR = 'span.price'

# ============================================================================
# NOTES
# ============================================================================

"""
HOW TO FIND/UPDATE SELECTORS:

1. Open Idealista.com in Chrome/Firefox
2. Open DevTools (F12)
3. Use "Select element" tool (Ctrl+Shift+C)
4. Hover over target element
5. In DevTools Elements tab, right-click element -> Copy -> Copy selector
6. Test selector in Console:
   document.querySelector("YOUR_SELECTOR")
   
7. For multiple elements:
   document.querySelectorAll("YOUR_SELECTOR")

BEST PRACTICES:
- Prefer data attributes: [data-testid="..."], [data-id="..."]
- Avoid deeply nested selectors (more than 3-4 levels)
- Use class names over IDs (classes less likely to change)
- Test selectors work even if page structure slightly changes
- Document alternative selectors as comments

RESEARCH FINDINGS (2025-11-01):
- Found: button[type="submit"] exists on homepage
- Found: form element exists on homepage  
- Found: input#free-search-operation-sale (radio button for operation type: sale/rent)
- Found: Cookie consent banner (didomi-host) blocks interactions - needs handling
- TODO: Actual city search input field needs manual inspection
- TODO: Results page selectors need verification after successful search

COMMON IDEALISTA PATTERNS:
- Search input: usually in header, with placeholder "Buscar..." or "ciudad"
- Results: typically article tags or divs with class "item"
- Links: usually <a> tags with href containing "/inmueble/" or "/alquiler-"
- Cookie banner: #didomi-host div that intercepts pointer events

NEXT STEPS FOR PHASE 2:
1. Handle cookie consent banner before search
2. Find and test actual city search input field
3. Verify results page selectors after search
4. Test property card selectors
5. Verify property page indicator selector
"""
