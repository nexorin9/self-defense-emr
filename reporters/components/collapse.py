"""Collapsible content block component for HTML reports."""

from typing import Optional, Callable


class CollapsibleSection:
    """Generates HTML collapsible/expandable sections."""

    def __init__(
        self,
        title: str,
        content: str,
        section_id: Optional[str] = None,
        default_open: bool = True,
        header_class: str = "",
        content_class: str = "",
    ):
        """Initialize a collapsible section.

        Args:
            title: Section title text
            content: HTML content to show when expanded
            section_id: Optional unique ID for the section
            default_open: Whether section starts expanded (default True)
            header_class: Additional CSS classes for the header
            content_class: Additional CSS classes for the content
        """
        self.title = title
        self.content = content
        self.section_id = section_id or f"collapse-{hash(title) % 100000}"
        self.default_open = default_open
        self.header_class = header_class
        self.content_class = content_class

    def render(self) -> str:
        """Render the collapsible section as HTML."""
        is_open = "open" if self.default_open else ""
        icon_class = "icon-expanded" if self.default_open else "icon-collapsed"

        return f'''
        <div class="collapsible {is_open}" id="{self.section_id}">
            <button class="collapsible-header {self.header_class}"
                    onclick="toggleCollapse('{self.section_id}')"
                    aria-expanded="{str(self.default_open).lower()}">
                <span class="collapsible-icon {icon_class}">▼</span>
                <span class="collapsible-title">{self.title}</span>
            </button>
            <div class="collapsible-content {self.content_class}">
                <div class="collapsible-content-inner">
                    {self.content}
                </div>
            </div>
        </div>
        '''


class AccordionSection:
    """Generates HTML accordion (only one open at a time)."""

    def __init__(
        self,
        sections: list[dict],
        allow_multiple: bool = False,
        accordion_id: str = "accordion",
    ):
        """Initialize an accordion.

        Args:
            sections: List of dicts with 'title' and 'content' keys
            allow_multiple: Whether multiple sections can be open at once
            accordion_id: Unique ID for this accordion
        """
        self.sections = sections
        self.allow_multiple = allow_multiple
        self.accordion_id = accordion_id

    def render(self) -> str:
        """Render the accordion as HTML."""
        if not self.sections:
            return ""

        html_parts = [
            f'<div class="accordion" id="{self.accordion_id}" '
            f'data-allow-multiple="{str(self.allow_multiple).lower()}">',
        ]

        for i, section in enumerate(self.sections):
            section_id = f"{self.accordion_id}-section-{i}"
            title = section.get("title", "")
            content = section.get("content", "")

            html_parts.append(f'''
            <div class="accordion-item">
                <button class="accordion-header"
                        onclick="toggleAccordion('{self.accordion_id}', '{section_id}')"
                        aria-expanded="false"
                        id="{section_id}-btn">
                    <span class="accordion-icon">▶</span>
                    <span class="accordion-title">{title}</span>
                </button>
                <div class="accordion-content"
                     id="{section_id}"
                     hidden>
                    <div class="accordion-content-inner">
                        {content}
                    </div>
                </div>
            </div>
            ''')

        html_parts.append('</div>')
        return '\n'.join(html_parts)


class TabSection:
    """Generates HTML tabbed content sections."""

    def __init__(
        self,
        tabs: list[dict],
        tab_id: str = "tabs",
        default_tab: int = 0,
    ):
        """Initialize a tabbed section.

        Args:
            tabs: List of dicts with 'title' and 'content' keys
            tab_id: Unique ID for this tab container
            default_tab: Index of the default active tab
        """
        self.tabs = tabs
        self.tab_id = tab_id
        self.default_tab = default_tab

    def render(self) -> str:
        """Render the tabbed section as HTML."""
        if not self.tabs:
            return ""

        tab_buttons = []
        tab_contents = []

        for i, tab in enumerate(self.tabs):
            title = tab.get("title", f"Tab {i + 1}")
            content = tab.get("content", "")
            is_active = i == self.default_tab

            tab_buttons.append(f'''
            <button class="tab-button {'active' if is_active else ''}"
                    onclick="openTab('{self.tab_id}', {i})"
                    id="{self.tab_id}-btn-{i}">
                {title}
            </button>
            ''')

            tab_contents.append(f'''
            <div class="tab-content {'active' if is_active else ''}"
                 id="{self.tab_id}-content-{i}">
                {content}
            </div>
            ''')

        return f'''
        <div class="tab-container" id="{self.tab_id}">
            <div class="tab-buttons">
                {''.join(tab_buttons)}
            </div>
            <div class="tab-contents">
                {''.join(tab_contents)}
            </div>
        </div>
        '''


class ExpandableList:
    """Generates HTML expandable list (show first N items, then expand)."""

    def __init__(
        self,
        items: list[str],
        max_shown: int = 5,
        item_prefix: str = "•",
        list_id: Optional[str] = None,
    ):
        """Initialize an expandable list.

        Args:
            items: List of item strings to display
            max_shown: Maximum number of items to show when collapsed
            item_prefix: Prefix for each list item (e.g., "•", "-", "1.")
            list_id: Optional unique ID for the list
        """
        self.items = items
        self.max_shown = max_shown
        self.item_prefix = item_prefix
        self.list_id = list_id or f"expand-list-{hash(str(items)) % 100000}"

    def render(self) -> str:
        """Render the expandable list as HTML."""
        if not self.items:
            return '<div class="expand-list-empty">暂无内容</div>'

        total = len(self.items)
        show_items = self.items[:self.max_shown]
        hidden_items = self.items[self.max_shown:]

        html_parts = [
            f'<div class="expand-list" id="{self.list_id}">',
            f'<ul class="expand-list-items">',
        ]

        # Always visible items
        for item in show_items:
            html_parts.append(f'<li class="expand-list-item">{item}</li>')

        # Hidden items
        if hidden_items:
            html_parts.append(
                f'<div class="expand-list-hidden" id="{self.list_id}-hidden" hidden>'
            )
            for item in hidden_items:
                html_parts.append(f'<li class="expand-list-item">{item}</li>')
            html_parts.append('</div>')

            hidden_count = len(hidden_items)
            html_parts.append(
                f'<button class="expand-list-toggle" '
                f'onclick="toggleExpandList(\'{self.list_id}\')">'
                f'显示其他 {hidden_count} 项 ▼</button>'
            )

        html_parts.extend([
            '</ul>',
            '</div>',
        ])

        return '\n'.join(html_parts)


def render_collapse_script() -> str:
    """Render the JavaScript required for collapsible components."""
    return '''
    <script>
    function toggleCollapse(sectionId) {
        const section = document.getElementById(sectionId);
        if (section) {
            section.classList.toggle('open');
            const icon = section.querySelector('.collapsible-icon');
            if (icon) {
                icon.classList.toggle('icon-expanded');
                icon.classList.toggle('icon-collapsed');
                icon.textContent = section.classList.contains('open') ? '▼' : '▶';
            }
        }
    }

    function toggleAccordion(accordionId, sectionId) {
        const accordion = document.getElementById(accordionId);
        if (!accordion) return;

        const allowMultiple = accordion.dataset.allowMultiple === 'true';

        // Close all sections unless allowMultiple is true
        if (!allowMultiple) {
            accordion.querySelectorAll('.accordion-content').forEach(content => {
                if (content.id !== sectionId) {
                    content.hidden = true;
                    const btn = document.getElementById(content.id.replace('-content', '-btn'));
                    if (btn) btn.setAttribute('aria-expanded', 'false');
                }
            });
            accordion.querySelectorAll('.accordion-icon').forEach(icon => {
                icon.textContent = '▶';
            });
        }

        // Toggle the clicked section
        const section = document.getElementById(sectionId);
        const btn = document.getElementById(sectionId + '-btn');
        const icon = btn ? btn.querySelector('.accordion-icon') : null;

        if (section) {
            const isHidden = section.hidden;
            section.hidden = !isHidden;
            if (btn) btn.setAttribute('aria-expanded', str(isHidden).toLowerCase());
            if (icon) icon.textContent = isHidden ? '▼' : '▶';
        }
    }

    function openTab(tabId, tabIndex) {
        // Deactivate all tab buttons and contents
        document.querySelectorAll(`#${tabId} .tab-button`).forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelectorAll(`#${tabId} .tab-content`).forEach(content => {
            content.classList.remove('active');
        });

        // Activate selected tab
        const btn = document.getElementById(`${tabId}-btn-${tabIndex}`);
        const content = document.getElementById(`${tabId}-content-${tabIndex}`);
        if (btn) btn.classList.add('active');
        if (content) content.classList.add('active');
    }

    function toggleExpandList(listId) {
        const hiddenDiv = document.getElementById(listId + '-hidden');
        const toggleBtn = document.querySelector(`#${listId} .expand-list-toggle`);

        if (hiddenDiv && toggleBtn) {
            const isHidden = hiddenDiv.hidden;
            hiddenDiv.hidden = !isHidden;
            toggleBtn.textContent = isHidden
                ? toggleBtn.textContent.replace('▼', '▲').replace('显示其他', '隐藏其他')
                : toggleBtn.textContent.replace('▲', '▼').replace('隐藏其他', '显示其他');
        }
    }
    </script>
    '''