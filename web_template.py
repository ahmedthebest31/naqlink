# web_template.py
# The browser page served by the LAN server. Kept in its own module so the
# HTML/CSS/JS does not clutter server_handler.py. PyInstaller bundles it
# automatically because server_handler imports it (no spec/datas change).
# Uses Jinja2 {{ variables }} and {% raw %} blocks for the CSS/JS sections.
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ direction }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="color-scheme" content="light dark">
    <meta name="description" content="Share files with anyone on your local network.">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <meta name="theme-color" content="#2563eb">
    <link rel="manifest" href="{{ url_for('manifest') }}">
    <title>{{ title }}</title>
    <style nonce="{{ csp_nonce }}">{% raw %}
        :root, :root[data-theme="light"] {
            color-scheme: light;
            --bg: #F8FAFC;
            --surface: #FFFFFF;
            --surface-alt: #F8FAFC;
            --text: #111827;
            --text-muted: #374151;
            --border: #E5E7EB;
            --border-strong: #9CA3AF;
            --link: #1E40AF;
            --link-hover: #1E3A8A;
            --btn-bg: #1E40AF;
            --btn-text: #FFFFFF;
            --btn-hover: #1E3A8A;
            --btn2-bg: #FFFFFF;
            --btn2-text: #1E40AF;
            --btn2-border: #D1D5DB;
            --btn2-hover: #F8FAFC;
            --chip-bg: #EFF6FF;
            --icon-text: #334155;
            --focus: #1E40AF;
            --ok-text: #065F46;
            --ok-bg: #ECFDF5;
            --ok-border: #A7F3D0;
            --shadow: 0 1px 3px rgba(0,0,0,0.06), 0 8px 24px rgba(0,0,0,0.05);
        }
        @media (prefers-color-scheme: dark) {
            :root:not([data-theme="light"]) {
                color-scheme: dark;
                --bg: #0F172A;
                --surface: #1E293B;
                --surface-alt: #26334A;
                --text: #F1F5F9;
                --text-muted: #CBD5E1;
                --border: #334155;
                --border-strong: #475569;
                --link: #93C5FD;
                --link-hover: #BFDBFE;
                --btn-bg: #93C5FD;
                --btn-text: #0F172A;
                --btn-hover: #BFDBFE;
                --btn2-bg: #1E293B;
                --btn2-text: #93C5FD;
                --btn2-border: #475569;
                --btn2-hover: #26334A;
                --chip-bg: #334155;
                --icon-text: #CBD5E1;
                --focus: #FBBF24;
                --ok-text: #A7F3D0;
                --ok-bg: #064E3B;
                --ok-border: #065F46;
                --shadow: 0 1px 3px rgba(0,0,0,0.4), 0 8px 24px rgba(0,0,0,0.35);
            }
        }
        :root[data-theme="dark"] {
            color-scheme: dark;
            --bg: #0F172A;
            --surface: #1E293B;
            --surface-alt: #26334A;
            --text: #F1F5F9;
            --text-muted: #CBD5E1;
            --border: #334155;
            --border-strong: #475569;
            --link: #93C5FD;
            --link-hover: #BFDBFE;
            --btn-bg: #93C5FD;
            --btn-text: #0F172A;
            --btn-hover: #BFDBFE;
            --btn2-bg: #1E293B;
            --btn2-text: #93C5FD;
            --btn2-border: #475569;
            --btn2-hover: #26334A;
            --chip-bg: #334155;
            --icon-text: #CBD5E1;
            --focus: #FBBF24;
            --ok-text: #A7F3D0;
            --ok-bg: #064E3B;
            --ok-border: #065F46;
            --shadow: 0 1px 3px rgba(0,0,0,0.4), 0 8px 24px rgba(0,0,0,0.35);
        }
        * { box-sizing: border-box; }
        html { -webkit-text-size-adjust: 100%; }
        body {
            margin: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: var(--bg);
            color: var(--text);
            font-size: 16px;
            line-height: 1.5;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }
        [hidden] { display: none !important; }
        .skip-link {
            position: absolute;
            inset-inline-start: -9999px;
            top: 0;
            z-index: 100;
            background: var(--surface);
            color: var(--link);
            padding: 0.75rem 1.25rem;
            font-weight: 600;
            border-end-end-radius: 8px;
        }
        .skip-link:focus {
            inset-inline-start: 0;
            outline: 3px solid var(--focus);
            outline-offset: 0;
        }
        a { color: var(--link); }
        a:hover { color: var(--link-hover); }
        :focus-visible {
            outline: 3px solid var(--focus);
            outline-offset: 2px;
        }
        .sr-only {
            position: absolute;
            width: 1px; height: 1px;
            margin: -1px; padding: 0;
            overflow: hidden;
            clip: rect(0 0 0 0);
            white-space: nowrap;
            border: 0;
        }
        .app-header {
            background: var(--surface);
            border-bottom: 1px solid var(--border);
        }
        .app-header-inner {
            max-width: 960px;
            margin: 0 auto;
            padding: 0.75rem 1.5rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
        }
        .brand {
            display: inline-flex;
            align-items: center;
            gap: 0.6rem;
            font-size: 1.125rem;
            font-weight: 700;
            letter-spacing: -0.025em;
            color: var(--text);
        }
        .brand svg { flex-shrink: 0; }
        .signout-form { margin: 0; }
        .signout-form .btn { min-height: 40px; padding: 0.25rem 0.875rem; font-size: 0.875rem; }
        .header-actions {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
        }
        .status {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.875rem;
            font-weight: 600;
            color: var(--ok-text);
            background: var(--ok-bg);
            border: 1px solid var(--ok-border);
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
        }
        .status::before {
            content: "";
            width: 8px; height: 8px;
            border-radius: 50%;
            background: currentColor;
        }
        main { flex: 1; width: 100%; }
        .container {
            max-width: 960px;
            margin: 0 auto;
            padding: 2rem 1.5rem 3rem;
            width: 100%;
        }
        h1 {
            font-size: 1.75rem;
            margin: 0 0 0.25rem;
            line-height: 1.25;
            letter-spacing: -0.025em;
        }
        .page-subtitle {
            margin: 0 0 2rem;
            color: var(--text-muted);
            font-size: 1rem;
            max-width: 65ch;
        }
        h2 {
            font-size: 1.125rem;
            margin: 0;
            letter-spacing: -0.01em;
        }
        .card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            box-shadow: var(--shadow);
            padding: 1.5rem;
            margin-bottom: 1.5rem;
        }
        .card-title {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.75rem;
            margin-bottom: 1rem;
        }
        .file-count {
            color: var(--text-muted);
            font-size: 0.875rem;
            margin-inline-end: auto;
        }
        form { margin: 0; }
        label {
            display: block;
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: var(--text);
        }
        .upload-row {
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
        }
        input[type="file"] {
            width: 100%;
            padding: 0.75rem;
            border: 2px dashed var(--border-strong);
            border-radius: 8px;
            background: var(--surface-alt);
            color: var(--text);
            font-size: 1rem;
            min-height: 48px;
        }
        .drop-hint {
            margin-top: 0.75rem;
            font-size: 0.875rem;
            color: var(--text-muted);
        }
        .card.drag-over {
            border-color: var(--focus);
            background: var(--chip-bg);
        }
        progress {
            width: 100%;
            height: 8px;
            margin-top: 0.75rem;
            border: none;
            border-radius: 999px;
        }
        progress::-webkit-progress-bar { background: var(--surface-alt); border-radius: 999px; }
        progress::-webkit-progress-value { background: var(--link); border-radius: 999px; }
        progress::-moz-progress-bar { background: var(--link); border-radius: 999px; }
        .upload-status {
            margin-top: 0.5rem;
            font-size: 0.875rem;
            color: var(--text-muted);
        }
        .btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 0.5rem;
            min-height: 48px;
            padding: 0.625rem 1.5rem;
            border-radius: 8px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            border: 1px solid transparent;
            text-decoration: none;
            transition: background-color 150ms ease;
            font-family: inherit;
        }
        .btn-primary {
            background: var(--btn-bg);
            color: var(--btn-text);
        }
        .btn-primary:hover { background: var(--btn-hover); }
        .btn-secondary {
            background: var(--btn2-bg);
            color: var(--btn2-text);
            border-color: var(--btn2-border);
        }
        .btn-secondary:hover { background: var(--btn2-hover); }
        .btn-icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 48px;
            height: 48px;
            border-radius: 8px;
            background: var(--surface);
            color: var(--text);
            border: 1px solid var(--border-strong);
            cursor: pointer;
            transition: background-color 150ms ease;
        }
        .btn-icon:hover { background: var(--surface-alt); }
        .search-wrap {
            position: relative;
            margin-bottom: 1rem;
        }
        .search-wrap input[type="search"] {
            width: 100%;
            min-height: 48px;
            padding: 0.625rem 2.75rem 0.625rem 0.875rem;
            border: 1px solid var(--border-strong);
            border-radius: 8px;
            background: var(--surface-alt);
            color: var(--text);
            font-size: 1rem;
        }
        .search-clear {
            position: absolute;
            inset-inline-end: 0.375rem;
            top: 50%;
            transform: translateY(-50%);
            width: 40px;
            height: 40px;
            border: none;
            border-radius: 8px;
            background: transparent;
            color: var(--text-muted);
            font-size: 1.25rem;
            cursor: pointer;
            line-height: 1;
        }
        .search-clear:hover { background: var(--surface); color: var(--text); }
        .file-list { list-style: none; margin: 0; padding: 0; }
        .file-item {
            display: flex;
            align-items: stretch;
            gap: 0.5rem;
        }
        .file-item + .file-item { margin-top: 0.5rem; }
        .file-item .file-link { flex: 1; min-width: 0; }
        .row-actions { display: inline-flex; gap: 0.35rem; flex-shrink: 0; align-items: center; }
        .row-actions a.btn-icon { text-decoration: none; }
        .guest-out { margin-top: 1rem; }
        .guest-out label { display: block; font-weight: 600; margin-bottom: 0.35rem; }
        .guest-out input { width: 100%; min-height: 44px; padding: 0.5rem; border: 1px solid var(--border-strong);
                           border-radius: 8px; background: var(--surface-alt); color: var(--text); font-size: 1rem; }
        .row-actions .btn-icon { width: 44px; height: auto; }
        .file-link {
            display: flex;
            align-items: center;
            gap: 0.875rem;
            min-height: 52px;
            padding: 0.5rem 0.875rem;
            border: 1px solid var(--border);
            border-radius: 8px;
            background: var(--surface-alt);
            color: var(--link);
            text-decoration: none;
            word-break: break-all;
            transition: border-color 150ms ease, background-color 150ms ease;
        }
        .file-link:hover {
            border-color: var(--border-strong);
            background: var(--surface);
            color: var(--link-hover);
            text-decoration: underline;
        }
        .icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 40px; height: 40px;
            flex-shrink: 0;
            border-radius: 8px;
            background: var(--chip-bg);
            font-size: 1.25rem;
            line-height: 1;
        }
        .icon svg { display: block; }
        .icon-video { color: #7C3AED; }
        .icon-audio { color: #0E7490; }
        .icon-image { color: #15803D; }
        .icon-archive { color: #B45309; }
        .icon-text { color: var(--icon-text); }
        .icon-folder { color: #B45309; }
        .file-name { flex: 1; min-width: 0; }
        .file-meta {
            color: var(--text-muted);
            font-size: 0.8125rem;
            white-space: nowrap;
            flex-shrink: 0;
            font-variant-numeric: tabular-nums;
        }
        .breadcrumbs { margin: 0 0 1rem; }
        .breadcrumbs ol {
            list-style: none;
            display: flex;
            flex-wrap: wrap;
            gap: 0.15rem;
            margin: 0;
            padding: 0;
            font-size: 0.9375rem;
        }
        .breadcrumbs li + li::before {
            content: "/";
            margin-inline-end: 0.4rem;
            color: var(--text-muted);
        }
        .breadcrumbs [aria-current="page"] { color: var(--text); font-weight: 600; }
        .file-download {
            color: var(--text-muted);
            font-size: 1.125rem;
            flex-shrink: 0;
        }
        .file-list.grid-view {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
            gap: 0.75rem;
        }
        /* A grid tile is narrow, so the tile stacks: the icon and the name on
           top, the row actions on their own line under them. Leaving the tile
           as a row put the action buttons beside the name in a 150px column,
           which squeezed the name to one character per line and pushed the
           buttons out over the neighbouring tile. */
        .file-list.grid-view .file-item {
            margin: 0;
            flex-direction: column;
            align-items: stretch;
            min-width: 0;
            /* The tile itself is the card, so the actions sit inside its border
               instead of hanging under it. */
            border: 1px solid var(--border);
            border-radius: 8px;
            background: var(--surface-alt);
            padding-bottom: 0.5rem;
        }
        .file-list.grid-view .file-item:hover { border-color: var(--border-strong); }
        .file-list.grid-view .file-item:focus-within { border-color: var(--border-strong); }
        .file-list.grid-view .file-link {
            flex-direction: column;
            text-align: center;
            justify-content: center;
            min-height: 132px;
            padding: 1rem 0.625rem 0.5rem;
            gap: 0.5rem;
            width: 100%;
            min-width: 0;
            border: none;
            border-radius: 0;
            background: transparent;
            word-break: normal;
            overflow-wrap: anywhere;
        }
        .file-list.grid-view .file-link:hover {
            border: none;
            background: transparent;
            color: var(--link-hover);
        }
        .file-list.grid-view .icon { width: 56px; height: 56px; font-size: 1.75rem; border-radius: 12px; }
        .file-list.grid-view .file-name {
            max-width: 100%;
            word-break: normal;
            overflow-wrap: anywhere;
        }
        .file-list.grid-view .row-actions {
            justify-content: center;
            flex-wrap: nowrap;
            min-width: 0;
            padding-inline: 0.375rem;
        }
        /* The buttons share the tile width instead of wrapping onto a second
           line, so every tile in a row keeps the same height. */
        .file-list.grid-view .row-actions .btn-icon {
            flex: 1 1 0;
            width: auto;
            min-width: 0;
            max-width: 44px;
        }
        .file-list.grid-view .file-download,
        .file-list.grid-view .file-meta { display: none; }
        .empty {
            padding: 2rem 1rem;
            text-align: center;
            color: var(--text-muted);
            border: 1px dashed var(--border-strong);
            border-radius: 8px;
            margin: 0;
        }
        .app-footer {
            border-top: 1px solid var(--border);
            background: var(--surface);
            padding: 1rem 1.5rem;
            text-align: center;
            color: var(--text-muted);
            font-size: 0.875rem;
        }
        .modal {
            position: fixed;
            inset: 0;
            z-index: 50;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .modal-backdrop {
            position: absolute;
            inset: 0;
            background: rgba(0, 0, 0, 0.6);
        }
        .modal-dialog {
            position: relative;
            z-index: 1;
            width: min(92vw, 900px);
            max-height: 90vh;
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            box-shadow: var(--shadow);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        .modal-header {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.75rem 1rem;
            border-bottom: 1px solid var(--border);
        }
        .modal-title {
            flex: 1;
            margin: 0;
            font-size: 1rem;
            word-break: break-all;
            color: var(--text);
        }
        .modal-close {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 44px;
            height: 44px;
            border: none;
            border-radius: 8px;
            background: transparent;
            color: var(--text);
            font-size: 1.5rem;
            cursor: pointer;
            line-height: 1;
        }
        .modal-close:hover { background: var(--surface-alt); }
        .modal-content {
            padding: 1rem;
            overflow: auto;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 200px;
        }
        .modal-content img { max-width: 100%; max-height: 65vh; border-radius: 8px; }
        .modal-content video, .modal-content audio { max-width: 100%; }
        .modal-content iframe { width: 100%; height: 65vh; border: 0; border-radius: 8px; }
        .modal-footer {
            display: flex;
            justify-content: flex-end;
            gap: 0.75rem;
            padding: 0.75rem 1rem;
            border-top: 1px solid var(--border);
        }
        @media (min-width: 640px) {
            .upload-row { flex-direction: row; align-items: center; }
            input[type="file"] { flex: 1; }
            .container { padding-inline: 2rem; }
        }
        /* A phone is the client this app is built for, so a row folds instead of
           squeezing the name: the whole row becomes one card, the name keeps the
           first line beside its icon, the size and date move under it, and the
           row actions follow on their own line. Above this width nothing
           changes. */
        @media (max-width: 560px) {
            .file-list:not(.grid-view) .file-item {
                flex-direction: column;
                align-items: stretch;
                gap: 0.25rem;
                padding: 0.5rem 0.75rem;
                border: 1px solid var(--border);
                border-radius: 8px;
                background: var(--surface-alt);
            }
            .file-list:not(.grid-view) .file-item + .file-item { margin-top: 0.5rem; }
            .file-list:not(.grid-view) .file-link {
                flex-wrap: wrap;
                row-gap: 0.25rem;
                min-height: 0;
                padding: 0;
                border: none;
                background: transparent;
            }
            .file-list:not(.grid-view) .file-name {
                flex: 1 1 auto;
                word-break: break-word;
                overflow-wrap: anywhere;
            }
            .file-list:not(.grid-view) .file-meta {
                flex-basis: 100%;
                white-space: normal;
            }
            .file-list:not(.grid-view) .row-actions { justify-content: flex-end; }
            /* One more header control than the row can hold at this width, so the
               actions drop under the brand instead of pushing the page sideways. */
            .app-header-inner { flex-wrap: wrap; row-gap: 0.5rem; }
            .header-actions { flex-wrap: wrap; justify-content: flex-end; }
        }
        /* Television mode: a remote sends arrow keys and Enter, the viewer sits
           far from the screen, and nothing can be read at phone size. The class
           is added by the script below for wide coarse-pointer screens or when
           the viewer asks for it. */
        body.tv-mode {
            font-size: 1.15rem;
        }
        body.tv-mode .file-link {
            min-height: 64px;
            padding: 14px 18px;
            border-radius: 12px;
        }
        body.tv-mode .file-name {
            font-size: 1.2rem;
        }
        body.tv-mode .file-meta {
            font-size: 1rem;
        }
        body.tv-mode .btn,
        body.tv-mode .btn-icon {
            min-height: 56px;
            min-width: 56px;
        }
        body.tv-mode :focus-visible {
            outline: 4px solid var(--focus);
            outline-offset: 3px;
            border-radius: 10px;
        }
        body.tv-mode .container {
            max-width: 1400px;
        }
        /* Display settings. The panel is a disclosure under its header button,
           and the choices it sets are classes on <html> so the head script can
           apply them before the first paint instead of flashing the defaults. */
        .display-wrap { position: relative; display: inline-flex; }
        .display-panel {
            position: absolute;
            top: calc(100% + 0.5rem);
            inset-inline-end: 0;
            z-index: 20;
            width: 17rem;
            max-width: calc(100vw - 1.5rem);
            padding: 1rem;
            background: var(--surface);
            border: 1px solid var(--border-strong);
            border-radius: 12px;
            box-shadow: var(--shadow);
            text-align: start;
        }
        .display-panel[hidden] { display: none; }
        .display-panel h2 { font-size: 1rem; margin: 0 0 0.75rem; }
        .display-choice {
            display: flex;
            align-items: center;
            gap: 0.6rem;
            margin: 0 0 0.5rem;
            font-weight: 500;
            color: var(--text);
            cursor: pointer;
        }
        .display-choice input { width: 1.15rem; height: 1.15rem; margin: 0; flex-shrink: 0; }
        .display-group { border: 0; padding: 0; margin: 0.75rem 0 0; }
        .display-group legend { font-weight: 600; padding: 0; margin-bottom: 0.35rem; }
        .display-close { margin-top: 0.85rem; width: 100%; justify-content: center; }
        :root.no-dates .file-date,
        :root.no-dates .file-sep { display: none; }
        :root.no-dates .file-meta.date-only { display: none; }
        :root.no-sizes .file-size,
        :root.no-sizes .file-sep { display: none; }
        :root.no-icons .file-link .icon { display: none; }
        @media (prefers-reduced-motion: reduce) {
            * { transition: none !important; }
        }
    {% endraw %}</style>
    <script nonce="{{ csp_nonce }}">{% raw %}
        (function () {
            var t = null;
            try { t = localStorage.getItem('theme'); } catch (e) {}
            if (t === 'dark' || t === 'light') {
                document.documentElement.setAttribute('data-theme', t);
            }
            var display = null;
            try { display = JSON.parse(localStorage.getItem('naqlinkDisplay') || 'null'); } catch (e) {}
            if (display && typeof display === 'object') {
                if (display.dates === false) { document.documentElement.classList.add('no-dates'); }
                if (display.sizes === false) { document.documentElement.classList.add('no-sizes'); }
                if (display.icons === false) { document.documentElement.classList.add('no-icons'); }
            }
        })();
    {% endraw %}</script>
</head>
<body data-path="{{ current_path }}">
    <a class="skip-link" href="#main">Skip to content</a>

    <header class="app-header">
        <div class="app-header-inner">
            <span class="brand">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false">
                    <path d="M3 7.5A2.5 2.5 0 0 1 5.5 5h3.2l1.9 2.2h7.9A2.5 2.5 0 0 1 21 9.7v7.8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5v-10Z" fill="#3B82F6"/>
                    <circle cx="8.5" cy="13.5" r="1.4" fill="#FFFFFF"/>
                    <circle cx="13.5" cy="16" r="1.4" fill="#FFFFFF"/>
                    <circle cx="15" cy="11" r="1.4" fill="#FFFFFF"/>
                </svg>
                <span>naqlink</span>
            </span>
            <span class="header-actions">
                <span class="status">{{ t("Online") }}</span>
                {% if password_enabled %}
                <form method="post" action="{{ url_for('logout') }}" class="signout-form">
                    <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
                    <button type="submit" class="btn btn-secondary">Sign out</button>
                </form>
                {% endif %}
                <button type="button" id="tvToggle" class="btn btn-secondary" aria-pressed="false" aria-label="{{ t('Turn on television mode') }}">{{ t("TV mode") }}</button>
                <span class="display-wrap">
                    <button type="button" id="displayToggle" class="btn-icon" aria-expanded="false" aria-controls="displayPanel" aria-label="{{ t('Display settings') }}">
                        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false">
                            <line x1="3" y1="7" x2="21" y2="7"></line>
                            <line x1="3" y1="12" x2="21" y2="12"></line>
                            <line x1="3" y1="17" x2="21" y2="17"></line>
                            <circle cx="9" cy="7" r="2.4" fill="var(--surface)"></circle>
                            <circle cx="15" cy="12" r="2.4" fill="var(--surface)"></circle>
                            <circle cx="8" cy="17" r="2.4" fill="var(--surface)"></circle>
                        </svg>
                    </button>
                    <div class="display-panel" id="displayPanel" role="group" aria-labelledby="displayPanelTitle" hidden>
                        <h2 id="displayPanelTitle">{{ t("Display settings") }}</h2>
                        <label class="display-choice" for="optDates">
                            <input type="checkbox" id="optDates" checked>
                            <span>{{ t("Show dates") }}</span>
                        </label>
                        <label class="display-choice" for="optSizes">
                            <input type="checkbox" id="optSizes" checked>
                            <span>{{ t("Show file sizes") }}</span>
                        </label>
                        <label class="display-choice" for="optIcons">
                            <input type="checkbox" id="optIcons" checked>
                            <span>{{ t("Show file icons") }}</span>
                        </label>
                        <fieldset class="display-group">
                            <legend>{{ t("View") }}</legend>
                            <label class="display-choice" for="optList">
                                <input type="radio" name="displayView" id="optList" value="list" checked>
                                <span>{{ t("List view") }}</span>
                            </label>
                            <label class="display-choice" for="optGrid">
                                <input type="radio" name="displayView" id="optGrid" value="grid">
                                <span>{{ t("Grid view") }}</span>
                            </label>
                        </fieldset>
                        <button type="button" class="btn btn-secondary display-close" id="displayClose">{{ t("Close") }}</button>
                    </div>
                </span>
                <button type="button" id="themeToggle" class="btn-icon" aria-pressed="false" aria-label="{{ t('Switch to dark mode') }}">
                    <svg id="iconSun" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false">
                        <circle cx="12" cy="12" r="4"></circle>
                        <line x1="12" y1="2" x2="12" y2="5"></line>
                        <line x1="12" y1="19" x2="12" y2="22"></line>
                        <line x1="2" y1="12" x2="5" y2="12"></line>
                        <line x1="19" y1="12" x2="22" y2="12"></line>
                        <line x1="4.9" y1="4.9" x2="7" y2="7"></line>
                        <line x1="17" y1="17" x2="19.1" y2="19.1"></line>
                        <line x1="4.9" y1="19.1" x2="7" y2="17"></line>
                        <line x1="17" y1="7" x2="19.1" y2="4.9"></line>
                    </svg>
                    <svg id="iconMoon" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false" hidden>
                        <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>
                    </svg>
                </button>
            </span>
        </div>
    </header>

    <main id="main" tabindex="-1">
        <div class="container">
            <h1>{{ title }}</h1>
            <p class="page-subtitle">{{ t("Share files with anyone on your local network.") }}</p>

            {% if not device_name %}
            <section class="card" id="deviceCard" aria-labelledby="device-heading">
                <h2 class="card-title" id="device-heading">{{ t("Name this device") }}</h2>
                <p class="page-subtitle" style="margin-bottom: 1rem;">
                    {{ t("Give this device a name so the share can show who is connected and so a video resumes where you left it on this device.") }}
                </p>
                <form id="deviceForm" class="upload-row">
                    <label for="deviceName" class="sr-only">{{ t("Device name") }}</label>
                    <input type="text" id="deviceName" name="name" maxlength="40"
                           placeholder="{{ t("Ahmed's phone") }}" autocomplete="off" required>
                    <button type="submit" class="btn btn-primary">{{ t("Save name") }}</button>
                </form>
            </section>
            {% endif %}

            {% if watching %}
            <section class="card" id="continueCard" aria-labelledby="continue-heading">
                <h2 class="card-title" id="continue-heading">{{ t("Continue watching") }}</h2>
                <ul class="file-list">
                    {% for item in watching %}
                    <li class="file-item">
                        <a class="file-link" href="{{ item.href }}">
                            <span class="icon icon-video" aria-hidden="true"></span>
                            <span class="file-name">{{ item.name }}</span>
                            <span class="file-meta">
                                {% if item.duration %}{{ (item.position / item.duration * 100)|round|int }}% watched{% endif %}
                            </span>
                        </a>
                    </li>
                    {% endfor %}
                </ul>
            </section>
            {% endif %}

            {% if allow_upload %}
            <section class="card" id="uploadCard" aria-labelledby="upload-heading">
                <h2 class="card-title" id="upload-heading">{{ t("Upload File") }}</h2>
                <form method="post" enctype="multipart/form-data" id="uploadForm" action="{{ url_for('index', path=current_path) }}">
                    <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
                    <label for="filetoupload">{{ t("Choose files to upload") }}</label>
                    <div class="upload-row">
                        <input type="file" name="filetoupload" id="filetoupload" multiple required>
                        <button type="submit" class="btn btn-primary">{{ t("Upload") }}</button>
                    </div>
                </form>
                <p class="drop-hint">{{ t("You can also drag and drop files here.") }}</p>
                <progress id="uploadProgress" max="100" value="0" aria-label="{{ t('Upload progress') }}" hidden></progress>
                <p class="upload-status" id="uploadStatus" hidden></p>
            </section>
            {% endif %}

            <section class="card" aria-labelledby="files-heading">
                <div class="card-title">
                    <h2 id="files-heading">{{ t("Shared Files") }}</h2>
                    <span class="file-count" id="file-count">{{ file_count_label }}</span>
                    <a class="btn btn-secondary" id="downloadZip" href="{{ url_for('download_folder_zip', folder=current_path) }}">{{ t("Download all as zip") }}</a>
                    <button type="button" id="toggleView" class="btn btn-secondary" aria-pressed="false" aria-controls="file-list">{{ t("List view") }}</button>
                </div>
                <div class="search-wrap">
                    <label for="fileSearch" class="sr-only">{{ t("Search files") }}</label>
                    <input type="search" id="fileSearch" placeholder="{{ t('Search files...') }}" autocomplete="off">
                    <button type="button" id="searchClear" class="search-clear" aria-label="{{ t('Clear search') }}" hidden>&#215;</button>
                </div>
                <p class="sr-only" id="searchStatus" role="status" aria-live="polite"></p>
                <p class="sr-only" id="actionStatus" role="status" aria-live="polite"></p>
                <div class="guest-out" id="guestOut" hidden>
                    <label for="guestUrl">Guest link</label>
                    <input type="text" id="guestUrl" readonly>
                </div>
                <nav class="breadcrumbs" aria-label="{{ t('Folder path') }}">
                    <ol>
                        {% for crumb in crumbs %}
                        <li>
                            {% if loop.last %}
                            <span aria-current="page">{{ crumb.name }}</span>
                            {% else %}
                            <a href="{{ url_for('index', path=crumb.path) }}">{{ crumb.name }}</a>
                            {% endif %}
                        </li>
                        {% endfor %}
                    </ol>
                </nav>
                <ul id="file-list" class="file-list">
                    {% for row in rows %}{{ row|safe }}{% endfor %}
                    {% if not rows %}<li class="empty">This folder is empty.</li>{% endif %}
                    <li class="empty" id="noResults" hidden>No files match your search.</li>
                </ul>
            </section>
        </div>
    </main>

    <footer class="app-footer">
        {{ t("Files are shared only within your local network.") }}
    </footer>

    <div id="previewModal" class="modal" role="dialog" aria-modal="true" aria-labelledby="previewTitle" aria-keyshortcuts="Escape" hidden>
        <div class="modal-backdrop"></div>
        <div class="modal-dialog">
            <div class="modal-header">
                <h2 class="modal-title" id="previewTitle"></h2>
                <button type="button" id="previewClose" class="modal-close" aria-label="{{ t('Close preview') }}">&#215;</button>
            </div>
            <div class="modal-content" id="previewContent"></div>
            <div class="modal-footer">
                <a id="previewDownload" class="btn btn-secondary" href="#" target="_blank" rel="noopener">Open original</a>
            </div>
        </div>
    </div>

    <script nonce="{{ csp_nonce }}">{% raw %}
        (function () {
            var doc = document;

            function ready(fn) {
                if (doc.readyState !== 'loading') { fn(); } else { doc.addEventListener('DOMContentLoaded', fn); }
            }

            function csrfToken() {
                var meta = doc.querySelector('meta[name="csrf-token"]');
                return meta ? meta.getAttribute('content') : '';
            }

            function postJson(url, payload) {
                return fetch(url, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrfToken() },
                    body: JSON.stringify(payload)
                }).then(function (response) {
                    return response.json().catch(function () { return {}; })
                        .then(function (body) { return { ok: response.ok, status: response.status, body: body }; });
                });
            }

            ready(function () {

                var toggleView = doc.getElementById('toggleView');
                var fileList = doc.getElementById('file-list');
                function currentView() {
                    return fileList && fileList.classList.contains('grid-view') ? 'grid' : 'list';
                }
                function applyView(view, remember) {
                    var grid = view === 'grid';
                    if (fileList) { fileList.classList.toggle('grid-view', grid); }
                    if (toggleView) {
                        toggleView.textContent = grid ? 'Grid view' : 'List view';
                        toggleView.setAttribute('aria-pressed', grid ? 'true' : 'false');
                    }
                    var listRadio = doc.getElementById('optList');
                    var gridRadio = doc.getElementById('optGrid');
                    if (listRadio) { listRadio.checked = !grid; }
                    if (gridRadio) { gridRadio.checked = grid; }
                    if (remember) {
                        try { localStorage.setItem('viewMode', view); } catch (e) {}
                    }
                }
                if (toggleView) {
                    toggleView.addEventListener('click', function () {
                        applyView(currentView() === 'grid' ? 'list' : 'grid', true);
                    });
                }
                var savedView = null;
                try { savedView = localStorage.getItem('viewMode'); } catch (e) {}
                applyView(savedView === 'grid' ? 'grid' : 'list', false);

                // Display settings: per device, in localStorage, applied without a
                // reload. The button opens a disclosure; focus moves to the first
                // choice, Escape closes it and puts focus back on the button.
                var displayBtn = doc.getElementById('displayToggle');
                var displayPanel = doc.getElementById('displayPanel');
                if (displayBtn && displayPanel) {
                    var DISPLAY_KEY = 'naqlinkDisplay';
                    var display = { dates: true, sizes: true, icons: true };
                    var savedDisplay = null;
                    try { savedDisplay = JSON.parse(localStorage.getItem(DISPLAY_KEY) || 'null'); } catch (e) {}
                    if (savedDisplay && typeof savedDisplay === 'object') {
                        if (typeof savedDisplay.dates === 'boolean') { display.dates = savedDisplay.dates; }
                        if (typeof savedDisplay.sizes === 'boolean') { display.sizes = savedDisplay.sizes; }
                        if (typeof savedDisplay.icons === 'boolean') { display.icons = savedDisplay.icons; }
                    }
                    var optDates = doc.getElementById('optDates');
                    var optSizes = doc.getElementById('optSizes');
                    var optIcons = doc.getElementById('optIcons');
                    function applyDisplay(remember) {
                        var root = doc.documentElement;
                        root.classList.toggle('no-dates', !display.dates);
                        root.classList.toggle('no-sizes', !display.sizes);
                        root.classList.toggle('no-icons', !display.icons);
                        if (optDates) { optDates.checked = display.dates; }
                        if (optSizes) { optSizes.checked = display.sizes; }
                        if (optIcons) { optIcons.checked = display.icons; }
                        if (remember) {
                            try { localStorage.setItem(DISPLAY_KEY, JSON.stringify(display)); } catch (e) {}
                        }
                    }
                    applyDisplay(false);
                    function watchChoice(key, box) {
                        if (!box) { return; }
                        box.addEventListener('change', function () {
                            display[key] = box.checked;
                            applyDisplay(true);
                        });
                    }
                    watchChoice('dates', optDates);
                    watchChoice('sizes', optSizes);
                    watchChoice('icons', optIcons);
                    function openPanel() {
                        displayPanel.hidden = false;
                        displayBtn.setAttribute('aria-expanded', 'true');
                        var first = displayPanel.querySelector('input');
                        if (first) { first.focus(); }
                    }
                    function closePanel(returnFocus) {
                        if (displayPanel.hidden) { return; }
                        displayPanel.hidden = true;
                        displayBtn.setAttribute('aria-expanded', 'false');
                        if (returnFocus) { displayBtn.focus(); }
                    }
                    displayBtn.addEventListener('click', function () {
                        if (displayPanel.hidden) { openPanel(); } else { closePanel(true); }
                    });
                    displayPanel.addEventListener('keydown', function (event) {
                        if (event.key === 'Escape' || event.key === 'Esc') {
                            event.preventDefault();
                            closePanel(true);
                        }
                    });
                    doc.addEventListener('click', function (event) {
                        if (displayPanel.hidden) { return; }
                        if (displayPanel.contains(event.target) || displayBtn.contains(event.target)) { return; }
                        closePanel(false);
                    });
                    var displayClose = doc.getElementById('displayClose');
                    if (displayClose) {
                        displayClose.addEventListener('click', function () { closePanel(true); });
                    }
                    var listRadio = doc.getElementById('optList');
                    var gridRadio = doc.getElementById('optGrid');
                    if (listRadio) {
                        listRadio.addEventListener('change', function () {
                            if (listRadio.checked) { applyView('list', true); }
                        });
                    }
                    if (gridRadio) {
                        gridRadio.addEventListener('change', function () {
                            if (gridRadio.checked) { applyView('grid', true); }
                        });
                    }
                }

                var themeBtn = doc.getElementById('themeToggle');
                if (themeBtn) {
                    function isDark() {
                        var a = doc.documentElement.getAttribute('data-theme');
                        if (a === 'dark') { return true; }
                        if (a === 'light') { return false; }
                        return !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
                    }
                    function refreshThemeUI() {
                        var dark = isDark();
                        themeBtn.setAttribute('aria-pressed', dark ? 'true' : 'false');
                        themeBtn.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
                        var sun = doc.getElementById('iconSun');
                        var moon = doc.getElementById('iconMoon');
                        if (sun) { sun.hidden = dark; }
                        if (moon) { moon.hidden = !dark; }
                    }
                    themeBtn.addEventListener('click', function () {
                        var next = isDark() ? 'light' : 'dark';
                        doc.documentElement.setAttribute('data-theme', next);
                        try { localStorage.setItem('theme', next); } catch (e) {}
                        refreshThemeUI();
                    });
                    refreshThemeUI();
                }

                // Television mode: bigger targets and arrow-key movement, because a
                // remote sends arrows and Enter and nothing else.
                var tvBtn = doc.getElementById('tvToggle');
                function tvWanted() {
                    var saved = null;
                    var asked = null;
                    try { asked = new URLSearchParams(window.location.search).get('tv'); } catch (e) {}
                    if (asked === '1' || asked === '0') {
                        try { localStorage.setItem('naqlink-tv', asked); } catch (e) {}
                        return asked === '1';
                    }
                    try { saved = localStorage.getItem('naqlink-tv'); } catch (e) {}
                    if (saved === '1') { return true; }
                    if (saved === '0') { return false; }
                    var coarse = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
                    return !!coarse && window.innerWidth >= 900;
                }
                function applyTvMode(on) {
                    doc.body.classList.toggle('tv-mode', on);
                    if (tvBtn) {
                        tvBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
                        tvBtn.setAttribute('aria-label', on ? 'Turn off television mode' : 'Turn on television mode');
                    }
                }
                applyTvMode(tvWanted());
                if (tvBtn) {
                    tvBtn.addEventListener('click', function () {
                        var next = !doc.body.classList.contains('tv-mode');
                        applyTvMode(next);
                        try { localStorage.setItem('naqlink-tv', next ? '1' : '0'); } catch (e) {}
                    });
                }
                function tvFocusables() {
                    var nodes = doc.querySelectorAll('.file-link, .btn, .btn-icon, .breadcrumb a');
                    return Array.prototype.filter.call(nodes, function (node) {
                        return node.offsetParent !== null && !node.disabled;
                    });
                }
                doc.addEventListener('keydown', function (event) {
                    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) { return; }
                    var key = event.key;
                    if (key !== 'ArrowDown' && key !== 'ArrowUp' && key !== 'ArrowLeft') { return; }
                    var target = event.target;
                    if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT')) { return; }
                    var list = tvFocusables();
                    if (!list.length) { return; }
                    var index = list.indexOf(target);
                    if (key === 'ArrowLeft') {
                        var up = doc.querySelector('.breadcrumb a');
                        if (up && target !== up) { event.preventDefault(); up.focus(); }
                        return;
                    }
                    event.preventDefault();
                    if (index === -1) { list[0].focus(); return; }
                    var next = key === 'ArrowDown' ? index + 1 : index - 1;
                    if (next < 0) { next = 0; }
                    if (next >= list.length) { next = list.length - 1; }
                    list[next].focus();
                });

                var searchInput = doc.getElementById('fileSearch');
                var clearBtn = doc.getElementById('searchClear');
                var noResults = doc.getElementById('noResults');
                var countEl = doc.getElementById('file-count');
                var searchStatus = doc.getElementById('searchStatus');
                if (searchInput && fileList) {
                    var items = Array.prototype.slice.call(fileList.querySelectorAll('.file-item'));
                    var totalItems = items.length;
                    function applyFilter() {
                        var q = searchInput.value.trim().toLowerCase();
                        var shown = 0;
                        items.forEach(function (li) {
                            var nameEl = li.querySelector('.file-name');
                            if (!nameEl) { return; }
                            var match = !q || nameEl.textContent.toLowerCase().indexOf(q) !== -1;
                            li.hidden = !match;
                            if (match) { shown++; }
                        });
                        if (noResults) { noResults.hidden = shown !== 0; }
                        if (countEl) {
                            countEl.textContent = q ? shown + ' of ' + totalItems + ' file' + (shown === 1 ? '' : 's') + ' shown' : totalItems + ' file' + (totalItems === 1 ? '' : 's');
                        }
                        if (searchStatus) {
                            searchStatus.textContent = q ? shown + ' of ' + totalItems + ' files shown' : 'All ' + totalItems + ' files shown';
                        }
                        if (clearBtn) { clearBtn.hidden = !q; }
                    }
                    searchInput.addEventListener('input', applyFilter);
                    if (clearBtn) {
                        clearBtn.addEventListener('click', function () {
                            searchInput.value = '';
                            applyFilter();
                            searchInput.focus();
                        });
                    }
                }

                var actionStatus = doc.getElementById('actionStatus');
                function announce(text) {
                    if (!actionStatus) { return; }
                    actionStatus.textContent = '';
                    window.setTimeout(function () { actionStatus.textContent = text; }, 50);
                }

                if (fileList && actionStatus) {
                    fileList.addEventListener('click', function (event) {
                        var button = event.target.closest ? event.target.closest('[data-action]') : null;
                        if (!button) { return; }
                        event.preventDefault();
                        var path = button.getAttribute('data-path');
                        var name = button.getAttribute('data-name');
                        var action = button.getAttribute('data-action');
                        var row = button.closest('.file-item');
                        if (action === 'delete') {
                            if (!window.confirm('Delete ' + name + '?')) { return; }
                            postJson('/api/delete', { path: path }).then(function (result) {
                                if (result.ok && row) {
                                    row.remove();
                                    announce('Deleted ' + name + '.');
                                } else {
                                    announce('Could not delete ' + name + '.');
                                }
                            }).catch(function () { announce('Could not delete ' + name + '.'); });
                        } else if (action === 'guest') {
                            var minutes = window.prompt('How many minutes should this guest link work?', '60');
                            if (!minutes) { return; }
                            postJson('/api/guest-links', { path: path, minutes: parseInt(minutes, 10) || 60 }).then(function (result) {
                                if (!result.ok) { announce('Could not create a guest link.'); return; }
                                var box = doc.getElementById('guestOut');
                                var field = doc.getElementById('guestUrl');
                                if (box && field) {
                                    field.value = window.location.origin + result.body.url;
                                    box.hidden = false;
                                    field.focus();
                                    field.select();
                                }
                                announce('Guest link ready for ' + name + '. It expires in ' + minutes + ' minutes.');
                            });
                        } else if (action === 'rename') {
                            var newName = window.prompt('New name for ' + name, name);
                            if (!newName || newName === name) { return; }
                            postJson('/api/rename', { path: path, name: newName }).then(function (result) {
                                if (result.ok) {
                                    var label = row ? row.querySelector('.file-name') : null;
                                    if (label) { label.textContent = result.body.name || newName; }
                                    announce('Renamed ' + name + ' to ' + (result.body.name || newName) + '.');
                                } else if (result.status === 409) {
                                    announce('A file called ' + newName + ' already exists.');
                                } else {
                                    announce('Could not rename ' + name + '.');
                                }
                            }).catch(function () { announce('Could not rename ' + name + '.'); });
                        }
                    });
                }

                var deviceForm = doc.getElementById('deviceForm');
                if (deviceForm) {
                    deviceForm.addEventListener('submit', function (event) {
                        event.preventDefault();
                        var field = doc.getElementById('deviceName');
                        var name = field ? field.value.trim() : '';
                        if (!name) { return; }
                        postJson('/api/devices/name', { name: name }).then(function (result) {
                            if (result.ok) { window.location.reload(); }
                            else { announce('Could not save that name.'); }
                        });
                    });
                }

                var uploadCard = doc.getElementById('uploadCard');
                var progress = doc.getElementById('uploadProgress');
                var uploadStatus = doc.getElementById('uploadStatus');
                var uploadForm = doc.getElementById('uploadForm');
                var uploadInput = doc.getElementById('filetoupload');
                var currentFolder = doc.body.getAttribute('data-path') || '';
                var CHUNK_SIZE = 4 * 1024 * 1024;

                function formatBytes(value) {
                    if (value < 1024) { return value + ' B'; }
                    var units = ['KB', 'MB', 'GB', 'TB'];
                    var index = -1;
                    do { value = value / 1024; index++; } while (value >= 1024 && index < units.length - 1);
                    return (value >= 10 ? Math.round(value) : value.toFixed(1)) + ' ' + units[index];
                }

                function formatDuration(seconds) {
                    if (!isFinite(seconds) || seconds < 0) { return 'a moment'; }
                    if (seconds < 60) { return Math.max(1, Math.round(seconds)) + 's'; }
                    var minutes = Math.floor(seconds / 60);
                    var rest = Math.round(seconds % 60);
                    if (minutes < 60) { return minutes + 'm ' + rest + 's'; }
                    return Math.floor(minutes / 60) + 'h ' + (minutes % 60) + 'm';
                }

                function sendRequest(method, url, body, headers, onProgress) {
                    return new Promise(function (resolve, reject) {
                        var xhr = new XMLHttpRequest();
                        xhr.open(method, url, true);
                        Object.keys(headers || {}).forEach(function (key) {
                            xhr.setRequestHeader(key, headers[key]);
                        });
                        if (xhr.upload && onProgress) {
                            xhr.upload.onprogress = function (event) { onProgress(event.loaded); };
                        }
                        xhr.onload = function () {
                            var data = {};
                            try { data = JSON.parse(xhr.responseText); } catch (error) { data = {}; }
                            if (xhr.status >= 200 && xhr.status < 300) { resolve(data); }
                            else { reject({ status: xhr.status, data: data }); }
                        };
                        xhr.onerror = function () { reject({ status: 0, data: {} }); };
                        xhr.send(body);
                    });
                }

                function uploadChunked(file, onProgress) {
                    return sendRequest('POST', '/api/upload/init',
                        JSON.stringify({ name: file.name, size: file.size, folder: currentFolder }),
                        { 'Content-Type': 'application/json', 'X-CSRF-Token': csrfToken() }
                    ).then(function (info) {
                        var offset = info.received || 0;
                        var size = info.chunk_size || CHUNK_SIZE;
                        function sendNext() {
                            if (offset >= file.size) { return info; }
                            var end = Math.min(offset + size, file.size);
                            var slice = file.slice(offset, end);
                            var start = offset;
                            return sendRequest(
                                'POST',
                                '/api/upload/chunk?upload_id=' + encodeURIComponent(info.upload_id) + '&offset=' + offset,
                                slice,
                                { 'Content-Type': 'application/octet-stream', 'X-CSRF-Token': csrfToken() },
                                function (loaded) { onProgress(start + loaded); }
                            ).then(function (result) {
                                offset = result.received;
                                return sendNext();
                            });
                        }
                        return sendNext();
                    }).then(function (info) {
                        return sendRequest('POST', '/api/upload/complete',
                            JSON.stringify({ upload_id: info.upload_id }),
                            { 'Content-Type': 'application/json', 'X-CSRF-Token': csrfToken() }
                        );
                    });
                }

                function uploadWhole(file, onProgress) {
                    var data = new FormData();
                    data.append('filetoupload', file);
                    return sendRequest(
                        'POST', '/?path=' + encodeURIComponent(currentFolder), data,
                        { 'X-CSRF-Token': csrfToken() }, onProgress
                    );
                }

                function refreshListing() {
                    return fetch('/api/list?path=' + encodeURIComponent(currentFolder), { headers: { 'Accept': 'application/json' } })
                        .then(function (response) { return response.json(); })
                        .then(function (data) {
                            if (!fileList) { return; }
                            fileList.innerHTML = data.rows.join('') + '<li class="empty" id="noResults" hidden>No files match your search.</li>';
                            if (!data.rows.length) {
                                fileList.insertAdjacentHTML('afterbegin', '<li class="empty">This folder is empty.</li>');
                            }
                            var counter = doc.getElementById('file-count');
                            if (counter) {
                                counter.textContent = data.count + ' item' + (data.count === 1 ? '' : 's');
                            }
                        })
                        .catch(function () {});
                }

                function uploadFiles(files) {
                    var total = files.length;
                    var totalBytes = 0;
                    for (var index = 0; index < total; index++) { totalBytes += files[index].size; }
                    var sentBytes = 0;
                    var done = 0;
                    var failed = [];
                    var startedAt = Date.now();

                    progress.hidden = false;
                    progress.max = Math.max(totalBytes, 1);
                    progress.value = 0;
                    uploadStatus.hidden = false;
                    announce('Uploading ' + total + ' file' + (total === 1 ? '' : 's') + '.');

                    function report(extra, inFlight) {
                        var uploaded = sentBytes + (inFlight || 0);
                        var elapsed = (Date.now() - startedAt) / 1000;
                        var speed = elapsed > 0 ? uploaded / elapsed : 0;
                        var remaining = speed > 0 ? (totalBytes - uploaded) / speed : Infinity;
                        uploadStatus.textContent = extra + ' ' + formatBytes(uploaded) + ' of ' + formatBytes(totalBytes) +
                            ' at ' + formatBytes(speed) + '/s, ' + formatDuration(remaining) + ' left.';
                    }

                    function finish() {
                        var uploaded = total - failed.length;
                        var message = uploaded + ' file' + (uploaded === 1 ? '' : 's') + ' uploaded';
                        if (failed.length) { message += '. Failed: ' + failed.join(', '); }
                        uploadStatus.textContent = message;
                        progress.hidden = true;
                        announce(message + '.');
                        refreshListing();
                    }

                    function nextFile(index) {
                        if (index >= total) { finish(); return; }
                        var file = files[index];
                        var base = sentBytes;
                        var send = file.size > CHUNK_SIZE ? uploadChunked : uploadWhole;
                        uploadStatus.textContent = 'Uploading ' + (index + 1) + ' of ' + total + ': ' + file.name;
                        send(file, function (loaded) {
                            progress.value = Math.min(base + loaded, totalBytes);
                            report('Uploading ' + (index + 1) + ' of ' + total + ': ' + file.name + ',', loaded);
                        }).then(function () {
                            sentBytes = base + file.size;
                            progress.value = sentBytes;
                            done++;
                            announce(file.name + ' uploaded.');
                            nextFile(index + 1);
                        }).catch(function () {
                            sentBytes = base + file.size;
                            failed.push(file.name);
                            nextFile(index + 1);
                        });
                    }

                    nextFile(0);
                }

                if (uploadCard && progress && uploadStatus) {
                    ['dragenter', 'dragover'].forEach(function (evt) {
                        uploadCard.addEventListener(evt, function (e) {
                            e.preventDefault();
                            e.stopPropagation();
                            uploadCard.classList.add('drag-over');
                        });
                    });
                    ['dragleave', 'drop'].forEach(function (evt) {
                        uploadCard.addEventListener(evt, function (e) {
                            e.preventDefault();
                            e.stopPropagation();
                            uploadCard.classList.remove('drag-over');
                        });
                    });
                    doc.addEventListener('dragover', function (e) { e.preventDefault(); });
                    doc.addEventListener('drop', function (e) { e.preventDefault(); });
                    uploadCard.addEventListener('drop', function (e) {
                        var files = e.dataTransfer ? e.dataTransfer.files : null;
                        if (!files || !files.length) { return; }
                        uploadFiles(Array.prototype.slice.call(files));
                    });
                    if (uploadForm) {
                        uploadForm.addEventListener('submit', function (event) {
                            event.preventDefault();
                            var files = uploadInput && uploadInput.files ? Array.prototype.slice.call(uploadInput.files) : [];
                            if (!files.length) { announce('Choose a file first.'); return; }
                            uploadFiles(files);
                            uploadForm.reset();
                        });
                    }
                }

                var previewTypes = {
                    image: ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp', 'svg', 'avif'],
                    video: ['mp4', 'webm', 'ogv', 'mov'],
                    audio: ['mp3', 'wav', 'ogg', 'oga', 'm4a', 'aac', 'flac'],
                    pdf: ['pdf']
                };
                function extOf(name) {
                    var i = name.lastIndexOf('.');
                    return i === -1 ? '' : name.slice(i + 1).toLowerCase();
                }
                function previewKind(name) {
                    var e = extOf(name);
                    for (var kind in previewTypes) {
                        if (previewTypes[kind].indexOf(e) !== -1) { return kind; }
                    }
                    return null;
                }

                var modal = doc.getElementById('previewModal');
                var previewContent = doc.getElementById('previewContent');
                var previewTitle = doc.getElementById('previewTitle');
                var previewClose = doc.getElementById('previewClose');
                var previewDownload = doc.getElementById('previewDownload');
                var lastTrigger = null;

                function closePreview() {
                    if (!modal || modal.hidden) { return; }
                    modal.hidden = true;
                    doc.body.style.overflow = '';
                    previewContent.innerHTML = '';
                    if (lastTrigger) { lastTrigger.focus(); }
                }

                if (modal && previewContent && previewClose && fileList) {
                    fileList.addEventListener('click', function (e) {
                        var link = e.target.closest ? e.target.closest('.file-link') : null;
                        if (!link || !modal || link.classList.contains('is-folder')) { return; }
                        var nameEl = link.querySelector('.file-name');
                        if (!nameEl) { return; }
                        var kind = previewKind(nameEl.textContent);
                        if (!kind) { return; }
                        e.preventDefault();
                        lastTrigger = link;
                        previewTitle.textContent = nameEl.textContent;
                        previewContent.innerHTML = '';
                        var href = link.getAttribute('href');
                        var node = null;
                        if (kind === 'image') {
                            node = doc.createElement('img');
                            node.src = href;
                            node.alt = '';
                        } else if (kind === 'video') {
                            node = doc.createElement('video');
                            node.src = href;
                            node.controls = true;
                        } else if (kind === 'audio') {
                            node = doc.createElement('audio');
                            node.src = href;
                            node.controls = true;
                        } else if (kind === 'pdf') {
                            node = doc.createElement('iframe');
                            node.src = href;
                            node.title = nameEl.textContent;
                        }
                        if (node) { previewContent.appendChild(node); }
                        previewDownload.setAttribute('href', href);
                        modal.hidden = false;
                        doc.body.style.overflow = 'hidden';
                        previewClose.focus();
                    });

                    modal.addEventListener('keydown', function (e) {
                        if (e.key === 'Escape') {
                            e.preventDefault();
                            closePreview();
                            return;
                        }
                        if (e.key !== 'Tab') { return; }
                        var focusables = modal.querySelectorAll('a[href], button, video, audio, iframe, [tabindex]:not([tabindex="-1"])');
                        if (!focusables.length) { return; }
                        var first = focusables[0];
                        var last = focusables[focusables.length - 1];
                        if (e.shiftKey && doc.activeElement === first) {
                            e.preventDefault();
                            last.focus();
                        } else if (!e.shiftKey && doc.activeElement === last) {
                            e.preventDefault();
                            first.focus();
                        }
                    });

                    previewClose.addEventListener('click', closePreview);
                    modal.querySelector('.modal-backdrop').addEventListener('click', closePreview);
                }
            });
        })();
    {% endraw %}</script>
</body>
</html>
"""

# The sign-in page. Served on its own so the file browser never renders for
# somebody who has not authenticated.
LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="{{ lang }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="color-scheme" content="light dark">
    <title>{{ title }}</title>
    <style nonce="{{ csp_nonce }}">
        :root {
            color-scheme: light dark;
            --bg: #F8FAFC; --surface: #FFFFFF; --text: #111827; --muted: #374151;
            --border: #D1D5DB; --btn: #1E40AF; --btn-text: #FFFFFF; --focus: #1E40AF;
            --error: #991B1B;
        }
        @media (prefers-color-scheme: dark) {
            :root { --bg: #0F172A; --surface: #1E293B; --text: #F1F5F9; --muted: #CBD5E1;
                    --border: #475569; --btn: #93C5FD; --btn-text: #0F172A; --focus: #FBBF24;
                    --error: #FCA5A5; }
        }
        * { box-sizing: border-box; }
        body { margin: 0; min-height: 100vh; display: flex; align-items: center; justify-content: center;
               background: var(--bg); color: var(--text); font-size: 16px; line-height: 1.5;
               font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
               padding: 1.5rem; }
        main { width: 100%; max-width: 380px; background: var(--surface); border: 1px solid var(--border);
               border-radius: 12px; padding: 1.75rem; }
        h1 { font-size: 1.375rem; margin: 0 0 0.25rem; }
        p.hint { margin: 0 0 1.5rem; color: var(--muted); font-size: 0.9375rem; }
        label { display: block; font-weight: 600; margin-bottom: 0.5rem; }
        input[type="password"] { width: 100%; min-height: 48px; padding: 0.625rem 0.75rem; font-size: 1rem;
                                 border: 1px solid var(--border); border-radius: 8px; background: var(--bg);
                                 color: var(--text); }
        :focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; }
        button { width: 100%; min-height: 48px; margin-top: 1rem; border: 0; border-radius: 8px;
                 background: var(--btn); color: var(--btn-text); font-size: 1rem; font-weight: 600;
                 cursor: pointer; font-family: inherit; }
        .error { color: var(--error); font-weight: 600; margin: 0.75rem 0 0; }
        .error:empty { display: none; }
    </style>
</head>
<body data-path="{{ current_path }}">
    <main id="main">
        <h1>naqlink</h1>
        <p class="hint">This share is protected. Enter the password shown in the naqlink window.</p>
        <form method="post" action="{{ url_for('login') }}">
            <input type="hidden" name="next" value="{{ next_url }}">
            <label for="password">{{ t("Password") }}</label>
            <input type="password" id="password" name="password" autocomplete="current-password"
                   required autofocus aria-describedby="login-error">
            <p class="error" id="login-error" role="alert">{{ error }}</p>
            <button type="submit">{{ t("Sign in") }}</button>
        </form>
    </main>
</body>
</html>
"""


# One row of the listing. Rendered on the server for the first paint and again
# by /api/list after an upload or a delete, so the markup exists in one place.
ROW_TEMPLATE = """
<li class="file-item">
{% set icons = {
    'icon-file': '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"></path><path d="M14 3v5h5"></path>',
    'icon-folder': '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>',
    'icon-video': '<rect x="3" y="5" width="18" height="14" rx="2"></rect><path d="M10 9.5l5 2.5-5 2.5z"></path>',
    'icon-audio': '<path d="M9 18V6l10-2v12"></path><circle cx="7" cy="18" r="2"></circle><circle cx="17" cy="16" r="2"></circle>',
    'icon-image': '<rect x="3" y="4" width="18" height="16" rx="2"></rect><circle cx="8.5" cy="9.5" r="1.5"></circle><path d="M21 16l-5-5-9 9"></path>',
    'icon-archive': '<path d="M4 5h16v4H4z"></path><path d="M6 9v10h12V9"></path><path d="M10 13h4"></path>',
    'icon-text': '<path d="M6 3h9l4 4v14H6z"></path><path d="M9 12h7"></path><path d="M9 16h7"></path>'
} %}
    {% if file.is_dir %}
    <a class="file-link is-folder" href="{{ url_for('index', path=file.relative) }}">
        <span class="icon {{ file.icon }}" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{{ icons.get(file.icon, icons['icon-file'])|safe }}</svg></span>
        <span class="file-name">{{ file.name }}</span>
        <span class="file-meta date-only"><span class="file-date">{{ file.modified|human_time }}</span></span>
    </a>
    {% else %}
    {% set playable = file.icon in ('icon-video', 'icon-audio') %}
    <a class="file-link" href="{{ url_for('watch', filename=file.relative) if playable else url_for('download_file', filename=file.relative) }}">
        <span class="icon {{ file.icon }}" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{{ icons.get(file.icon, icons['icon-file'])|safe }}</svg></span>
        <span class="file-name">{{ file.name }}</span>
        <span class="file-meta"><span class="file-size">{{ file.size|human_size }}</span> <span class="file-sep" aria-hidden="true">&#183;</span> <span class="file-date">{{ file.modified|human_time }}</span></span>
    </a>
    {% endif %}
    {% if allow_delete or not file.is_dir %}
    <div class="row-actions">
        <button type="button" class="btn-icon" data-action="guest" data-path="{{ file.relative }}" data-name="{{ file.name }}" aria-label="Create a guest link for {{ file.name }}" title="Guest link">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" focusable="false"><path d="M10 13a5 5 0 0 0 7 0l2-2a5 5 0 0 0-7-7l-1 1"></path><path d="M14 11a5 5 0 0 0-7 0l-2 2a5 5 0 0 0 7 7l1-1"></path></svg>
        </button>
        {% if not file.is_dir %}
        <a class="btn-icon" href="{{ url_for('download_file', filename=file.relative) }}" download aria-label="Download {{ file.name }}" title="Download">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" focusable="false"><path d="M12 3v12"></path><path d="M7 12l5 5 5-5"></path><path d="M5 21h14"></path></svg>
        </a>
        {% endif %}
        {% if allow_delete %}
        <button type="button" class="btn-icon" data-action="rename" data-path="{{ file.relative }}" data-name="{{ file.name }}" aria-label="Rename {{ file.name }}" title="Rename">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" focusable="false"><path d="M12 20h9"></path><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"></path></svg>
        </button>
        <button type="button" class="btn-icon" data-action="delete" data-path="{{ file.relative }}" data-name="{{ file.name }}" aria-label="Delete {{ file.name }}" title="Delete">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" focusable="false"><path d="M3 6h18"></path><path d="M8 6V4h8v2"></path><path d="M6 6l1 14h10l1-14"></path></svg>
        </button>
        {% endif %}
    </div>
    {% endif %}
</li>
"""


# The player page. It exists because a direct file URL gives the browser no
# place to remember a position: the page owns the video element, so it can
# resume, save, and offer the file itself as a fallback.
PLAYER_TEMPLATE = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ direction }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="color-scheme" content="light dark">
    <meta name="csrf-token" content="{{ csrf_token }}">
    <title>{{ name }} - naqlink</title>
    <style nonce="{{ csp_nonce }}">
        :root { color-scheme: light dark; --bg: #0F172A; --surface: #1E293B; --text: #F1F5F9;
                --muted: #CBD5E1; --focus: #FBBF24; --link: #93C5FD; }
        * { box-sizing: border-box; }
        body { margin: 0; background: var(--bg); color: var(--text); font-family: -apple-system,
               BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; font-size: 17px; line-height: 1.5; }
        header { display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center; padding: 0.75rem 1rem;
                 border-bottom: 1px solid #334155; }
        h1 { font-size: 1.125rem; margin: 0; flex: 1; word-break: break-all; }
        main { padding: 1rem; max-width: 1100px; margin: 0 auto; }
        video, audio { width: 100%; background: #000; border-radius: 8px; }
        video { max-height: 78vh; }
        a { color: var(--link); }
        .btn { display: inline-flex; align-items: center; min-height: 48px; padding: 0.5rem 1rem;
               border: 1px solid #475569; border-radius: 8px; color: var(--text); text-decoration: none;
               font-weight: 600; }
        :focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; }
        .status { margin: 0.75rem 0 0; color: var(--muted); }
        .notice { margin-top: 1rem; padding: 1rem; border: 1px solid #7C2D12; background: #431407;
                  border-radius: 8px; }
        .notice h2 { margin: 0 0 0.5rem; font-size: 1rem; }
        .actions { display: flex; flex-wrap: wrap; gap: 0.75rem; margin-top: 1rem; }
    </style>
</head>
<body data-key="{{ media_key }}" data-device-sync="{{ '1' if media_sync else '0' }}">
    <header>
        <h1>{{ name }}</h1>
        <a class="btn" href="{{ index_url }}">{{ t("Back to files") }}</a>
    </header>
    <main>
        <p class="status" id="playerStatus" role="status" aria-live="polite"></p>
        <video id="player" controls preload="metadata" playsinline aria-describedby="playerStatus"
               {% if mime_type %}data-mime="{{ mime_type }}"{% endif %}>
            <source src="{{ media_url }}" type="{{ mime_type or 'video/mp4' }}">
            {% if subtitle_url %}
            <track kind="subtitles" src="{{ subtitle_url }}" srclang="{{ lang }}" label="{{ subtitle_label }}" default>
            {% endif %}
        </video>
        <div class="notice" id="unsupportedNotice" hidden>
            <h2>{{ t("This browser cannot play this file") }}</h2>
            <p id="unsupportedDetail"></p>
        </div>
        <div class="actions">
            <a class="btn" href="{{ media_url }}" download>{{ t("Download the file instead") }}</a>
            <a class="btn" href="{{ media_url }}" target="_blank" rel="noopener">{{ t("Open the raw file") }}</a>
        </div>
    </main>
    <script nonce="{{ csp_nonce }}">
        (function () {
            var video = document.getElementById('player');
            var status = document.getElementById('playerStatus');
            var notice = document.getElementById('unsupportedNotice');
            var detail = document.getElementById('unsupportedDetail');
            var key = document.body.getAttribute('data-key');
            var namedDevice = '{{ device_name }}';
            var sync = document.body.getAttribute('data-device-sync') === '1';
            var mime = video.getAttribute('data-mime') || 'video/mp4';
            var saveTimer = 0;

            function announce(text) { status.textContent = text; }
            function format(seconds) {
                var total = Math.max(0, Math.round(seconds));
                var hours = Math.floor(total / 3600);
                var minutes = Math.floor((total % 3600) / 60);
                var rest = total % 60;
                var mm = (minutes < 10 ? '0' : '') + minutes;
                var ss = (rest < 10 ? '0' : '') + rest;
                return hours ? hours + ':' + mm + ':' + ss : mm + ':' + ss;
            }
            function deviceId() {
                if (namedDevice) { return namedDevice; }
                var id = null;
                try { id = localStorage.getItem('naqlinkDevice'); } catch (e) {}
                if (!id) {
                    id = 'device-' + Math.random().toString(36).slice(2, 10);
                    try { localStorage.setItem('naqlinkDevice', id); } catch (e) {}
                }
                return id;
            }
            function csrfToken() {
                var meta = document.querySelector('meta[name="csrf-token"]');
                return meta ? meta.getAttribute('content') : '';
            }
            function localPosition() {
                var value = NaN;
                try { value = parseFloat(localStorage.getItem('pos:' + key)); } catch (e) {}
                return isFinite(value) ? value : 0;
            }
            function savePosition(position) {
                if (!isFinite(position) || position < 1) { return; }
                try { localStorage.setItem('pos:' + key, String(position)); } catch (e) {}
                if (!sync) { return; }
                fetch('/api/media/state', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrfToken() },
                    body: JSON.stringify({
                        key: key,
                        device: deviceId(),
                        position: position,
                        duration: video.duration || 0,
                        name: document.title.replace(' - naqlink', '')
                    })
                }).catch(function () {});
            }

            if (!video.canPlayType(mime)) {
                video.hidden = true;
                notice.hidden = false;
                detail.textContent = 'This browser reports that it cannot play ' + mime +
                    '. Use the download link below, or open the file in a different browser.';
                announce('This file cannot be played in this browser.');
                return;
            }

            video.addEventListener('loadedmetadata', function () {
                var candidates = [localPosition()];
                function resumeWith(position) {
                    var duration = video.duration || 0;
                    if (position > 5 && (!duration || position < duration - 10)) {
                        video.currentTime = position;
                        announce('Resumed at ' + format(position) + '.');
                    }
                }
                if (!sync) { resumeWith(candidates[0]); return; }
                fetch('/api/media/state?key=' + encodeURIComponent(key) + '&device=' + encodeURIComponent(deviceId()))
                    .then(function (response) { return response.json(); })
                    .then(function (data) {
                        candidates.push(data && data.position ? data.position : 0);
                        resumeWith(Math.max.apply(null, candidates));
                    })
                    .catch(function () { resumeWith(candidates[0]); });
            });

            video.addEventListener('timeupdate', function () {
                if (Date.now() - saveTimer < 5000) { return; }
                saveTimer = Date.now();
                savePosition(video.currentTime);
            });
            video.addEventListener('pause', function () { savePosition(video.currentTime); });
            video.addEventListener('ended', function () {
                savePosition(video.duration);
                announce('Finished.');
            });
            video.addEventListener('error', function () {
                notice.hidden = false;
                detail.textContent = 'The browser started loading the file but could not decode it. ' +
                    'Use the download link below.';
                announce('This file could not be played.');
            });
        })();
    </script>
</body>
</html>
"""


# What a guest sees: only the one file or folder the link was made for, with
# no way to walk up to the rest of the share.
GUEST_TEMPLATE = """
<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ direction }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="color-scheme" content="light dark">
    <title>{{ name }} - naqlink</title>
    <style nonce="{{ csp_nonce }}">
        :root { color-scheme: light dark; --bg: #F8FAFC; --surface: #FFFFFF; --text: #111827;
                --muted: #374151; --border: #E5E7EB; --btn: #1E40AF; --btn-text: #FFFFFF; --focus: #1E40AF; }
        @media (prefers-color-scheme: dark) {
            :root { --bg: #0F172A; --surface: #1E293B; --text: #F1F5F9; --muted: #CBD5E1;
                    --border: #334155; --btn: #93C5FD; --btn-text: #0F172A; --focus: #FBBF24; }
        }
        * { box-sizing: border-box; }
        body { margin: 0; background: var(--bg); color: var(--text); font-size: 16px; line-height: 1.5;
               font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; }
        main { max-width: 760px; margin: 0 auto; padding: 2rem 1.25rem 3rem; }
        h1 { font-size: 1.5rem; margin: 0 0 0.25rem; word-break: break-all; }
        .hint { color: var(--muted); margin: 0 0 1.5rem; }
        .btn { display: inline-flex; align-items: center; justify-content: center; min-height: 48px;
               padding: 0.625rem 1.25rem; border-radius: 8px; background: var(--btn); color: var(--btn-text);
               text-decoration: none; font-weight: 600; }
        .btn.secondary { background: transparent; color: var(--text); border: 1px solid var(--border); }
        .actions { display: flex; flex-wrap: wrap; gap: 0.75rem; margin-bottom: 1.5rem; }
        :focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; }
        ul { list-style: none; padding: 0; margin: 0; }
        li { border: 1px solid var(--border); border-radius: 8px; padding: 0.75rem 1rem; margin-bottom: 0.5rem;
             background: var(--surface); }
        li a { color: inherit; text-decoration: none; display: flex; gap: 0.75rem; align-items: center; }
        li a:hover { text-decoration: underline; }
        .file-meta { margin-inline-start: auto; color: var(--muted); font-size: 0.8125rem; }
        .icon svg { display: block; }
    </style>
</head>
<body>
    <main>
        <h1>{{ name }}</h1>
        <p class="hint">Shared through a guest link. It stops working at {{ expires_at }}.</p>
        <div class="actions">
            {% if file_url %}<a class="btn" href="{{ file_url }}" download>Download</a>{% endif %}
            {% if watch_url %}<a class="btn secondary" href="{{ watch_url }}">Play</a>{% endif %}
            {% if zip_url %}<a class="btn" href="{{ zip_url }}">Download all as zip</a>{% endif %}
        </div>
        {% if rows %}
        <ul>
            {% for row in rows %}{{ row|safe }}{% endfor %}
        </ul>
        {% endif %}
    </main>
</body>
</html>
"""
