"""Modern blue-and-white medical styling and reusable vital-sign card components."""

import html
import streamlit as st


def _render_html(markup: str) -> None:
    """
    Render raw HTML/CSS safely in Streamlit without Markdown code-block escaping.

    Stripping leading whitespace and blank lines ensures Streamlit's Markdown
    parser treats the entire block as raw HTML rather than an indented code block.
    """
    clean_markup = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(clean_markup, unsafe_allow_html=True)


def inject_medical_theme() -> None:
    """Apply responsive blue-and-white healthcare styling across the Streamlit app."""
    _render_html(
        """
        <style>
        .stApp {
            background: linear-gradient(180deg, #F4F8FD 0%, #FFFFFF 45%, #F7FAFE 100%);
            color: #13293D;
        }
        .sp-hero {
            background: linear-gradient(135deg, #0B4F8A 0%, #1673C2 100%);
            color: #FFFFFF;
            padding: 1.25rem 1.5rem;
            border-radius: 14px;
            box-shadow: 0 6px 18px rgba(11, 79, 138, 0.14);
            margin-bottom: 1rem;
        }
        .sp-hero-title {
            font-size: 1.65rem;
            font-weight: 700;
            margin: 0;
            letter-spacing: -0.01em;
        }
        .sp-hero-sub {
            font-size: 0.95rem;
            opacity: 0.92;
            margin-top: 0.25rem;
        }
        .sp-role-pill {
            display: inline-block;
            background: rgba(255, 255, 255, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.35);
            color: #FFFFFF;
            padding: 0.22rem 0.7rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-top: 0.55rem;
        }
        .sp-vital-card {
            background: #FFFFFF;
            border: 1px solid #DCE8F6;
            border-top: 4px solid #1673C2;
            border-radius: 12px;
            padding: 0.95rem 1rem;
            box-shadow: 0 2px 10px rgba(15, 76, 129, 0.05);
            margin-bottom: 0.75rem;
            min-height: 132px;
        }
        .sp-vital-card.alert {
            border-top-color: #D9534F;
            background: #FFFDFD;
            border-color: #F3D4D3;
        }
        .sp-vital-label {
            font-size: 0.82rem;
            font-weight: 600;
            color: #4A6580;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }
        .sp-vital-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #0D3B66;
            margin: 0.25rem 0 0.15rem 0;
        }
        .sp-vital-card.alert .sp-vital-value {
            color: #B52B27;
        }
        .sp-vital-meta {
            font-size: 0.78rem;
            color: #5C7690;
            margin-bottom: 0.45rem;
        }
        .sp-badge {
            display: inline-block;
            font-size: 0.74rem;
            font-weight: 600;
            padding: 0.18rem 0.55rem;
            border-radius: 999px;
        }
        .sp-badge-normal {
            background: #E7F4FE;
            color: #0F5EA8;
            border: 1px solid #BFE0FB;
        }
        .sp-badge-alert {
            background: #FDECEA;
            color: #B52B27;
            border: 1px solid #F7C5C2;
        }
        .sp-disclaimer {
            background: #EEF5FC;
            border-left: 4px solid #0F5EA8;
            padding: 0.75rem 1rem;
            border-radius: 8px;
            font-size: 0.84rem;
            color: #244361;
            margin-top: 0.75rem;
            margin-bottom: 0.75rem;
        }
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E1ECF7;
        }
        </style>
        """
    )


def render_hero_banner(title: str, subtitle: str, role_label: str) -> None:
    """Render the blue-and-white header banner with the active role badge."""
    _render_html(
        f"""
        <div class="sp-hero">
            <div class="sp-hero-title">{html.escape(title)}</div>
            <div class="sp-hero-sub">{html.escape(subtitle)}</div>
            <div class="sp-role-pill">{html.escape(role_label)}</div>
        </div>
        """
    )


def render_vital_card(
    label: str,
    value_text: str,
    demo_range: str,
    status_label: str,
    tone: str = "normal",
    delta_text: str = "",
) -> None:
    """Render an individual vital-sign card with status badge and demo range."""
    card_cls = "sp-vital-card alert" if tone == "alert" else "sp-vital-card"
    badge_cls = "sp-badge sp-badge-alert" if tone == "alert" else "sp-badge sp-badge-normal"
    delta_line = f" • {html.escape(delta_text)}" if delta_text else ""

    _render_html(
        f"""
        <div class="{card_cls}">
            <div class="sp-vital-label">{html.escape(label)}</div>
            <div class="sp-vital-value">{html.escape(value_text)}</div>
            <div class="sp-vital-meta">Demo target: {html.escape(demo_range)}{delta_line}</div>
            <span class="{badge_cls}">{html.escape(status_label)}</span>
        </div>
        """
    )


def render_disclaimer(text: str) -> None:
    """Render the non-diagnostic prototype notice."""
    _render_html(
        f'<div class="sp-disclaimer"><strong>Important Notice:</strong> {html.escape(text)}</div>'
    )
