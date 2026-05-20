"""
MarkItDown Web UI — Visual interface for markitdown conversions.
Run: python web_app.py
"""

import io
import json
import os
import tempfile
import traceback
import zipfile
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request, send_file
from markitdown import MarkItDown

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024  # 500 MB

md = MarkItDown()

ACCEPTED_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt",
    ".html", ".htm", ".csv", ".tsv", ".json", ".xml",
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff",
    ".mp3", ".wav", ".m4a", ".ogg", ".flac",
    ".zip", ".txt", ".md", ".rst", ".rtf", ".ipynb", ".msg", ".eml",
}

HTML = r"""<!DOCTYPE html>
<html lang="es" data-theme="dark">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>MarkItDown · Visual Studio</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<script src="https://cdnjs.cloudflare.com/ajax/libs/marked/9.1.6/marked.min.js"></script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css" id="hljs-theme"/>
<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
<style>
/* ── Design Tokens ──────────────────────────────────────────────────────── */
:root, [data-theme="light"] {
  --bg:             #f8fafc;
  --bg-gradient:    linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
  --surface:        rgba(255, 255, 255, 0.85);
  --surface-2:      rgba(255, 255, 255, 0.95);
  --surface-3:      #f1f5f9;
  --border:         rgba(15, 23, 42, 0.08);
  --border-focus:   #6366f1;
  --text:           #0f172a;
  --text-muted:     #64748b;
  --text-faint:     #94a3b8;
  --primary:        #6366f1;
  --primary-hover:  #4f46e5;
  --primary-hl:     rgba(99, 102, 241, 0.1);
  --success:        #10b981;
  --error:          #ef4444;
  --warn:           #f59e0b;
  --shadow-sm:      0 1px 2px rgba(0,0,0,0.05);
  --shadow-md:      0 8px 24px rgba(149, 157, 165, 0.15);
  --radius-sm:      8px;
  --radius-md:      12px;
  --radius-lg:      16px;
  --font-body:      'Inter', system-ui, sans-serif;
  --font-mono:      'JetBrains Mono', monospace;
  --transition:     0.2s cubic-bezier(0.4, 0, 0.2, 1);
  --blur:           blur(12px);
}
[data-theme="dark"] {
  --bg:             #09090b;
  --bg-gradient:    radial-gradient(circle at 50% 0%, #1a1a24 0%, #09090b 100%);
  --surface:        rgba(24, 24, 27, 0.65);
  --surface-2:      rgba(39, 39, 42, 0.8);
  --surface-3:      #27272a;
  --border:         rgba(255, 255, 255, 0.08);
  --border-focus:   #818cf8;
  --text:           #f4f4f5;
  --text-muted:     #a1a1aa;
  --text-faint:     #52525b;
  --primary:        #818cf8;
  --primary-hover:  #a5b4fc;
  --primary-hl:     rgba(129, 140, 248, 0.15);
  --success:        #34d399;
  --error:          #f87171;
  --warn:           #fbbf24;
  --shadow-sm:      0 1px 2px rgba(0,0,0,0.5);
  --shadow-md:      0 12px 32px rgba(0,0,0,0.4);
}

/* ── Reset & Base ───────────────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; }
body {
  font-family: var(--font-body);
  font-size: 14px;
  line-height: 1.6;
  color: var(--text);
  background: var(--bg);
  background-image: var(--bg-gradient);
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  transition: background 0.3s ease, color 0.3s ease;
}
button { cursor: pointer; border: none; background: none; font: inherit; color: inherit; outline: none; }
input, textarea, select { font: inherit; color: inherit; }
:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; border-radius: var(--radius-sm); }

::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-faint); }

/* ── App Layout ─────────────────────────────────────────────────────────── */
.app-container {
  display: flex;
  flex-direction: column;
  height: 100dvh;
  padding: 16px;
  gap: 16px;
  max-width: 1600px;
  margin: 0 auto;
  width: 100%;
}

/* ── Header ─────────────────────────────────────────────────────────────── */
header {
  height: 60px;
  background: var(--surface);
  backdrop-filter: var(--blur);
  -webkit-backdrop-filter: var(--blur);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  flex-shrink: 0;
  box-shadow: var(--shadow-sm);
}
.logo { display: flex; align-items: center; gap: 12px; }
.logo-mark {
  width: 34px; height: 34px;
  background: linear-gradient(135deg, var(--primary), #c084fc);
  border-radius: var(--radius-md);
  display: flex; align-items: center; justify-content: center;
  color: #fff; box-shadow: 0 2px 10px rgba(99,102,241,0.3);
}
.logo-name { font-size: 16px; font-weight: 700; letter-spacing: -0.3px; }
.logo-name span { background: linear-gradient(to right, var(--primary), #c084fc); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.version-tag {
  font-size: 10px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
  color: var(--primary); background: var(--primary-hl); padding: 3px 8px; border-radius: 99px; margin-left: 6px;
}
.header-right { display: flex; align-items: center; gap: 16px; }
.header-stats { display: none; align-items: center; gap: 8px; }
.header-stats.visible { display: flex; }
.stat-chip {
  display: flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600;
  background: var(--surface-3); border: 1px solid var(--border); padding: 4px 10px; border-radius: 99px;
}
.stat-chip.done  { color: var(--success); border-color: rgba(52, 211, 153, 0.3); background: rgba(52, 211, 153, 0.1); }
.stat-chip.error { color: var(--error); border-color: rgba(248, 113, 113, 0.3); background: rgba(248, 113, 113, 0.1); }
.icon-btn {
  width: 36px; height: 36px; display: flex; align-items: center; justify-content: center;
  border-radius: var(--radius-md); color: var(--text-muted); transition: all var(--transition); border: 1px solid transparent;
}
.icon-btn:hover { background: var(--surface-2); color: var(--text); border-color: var(--border); transform: translateY(-1px); }

/* ── Main Work Area ─────────────────────────────────────────────────────── */
main {
  display: grid;
  grid-template-columns: 340px 1fr;
  gap: 16px;
  flex: 1;
  overflow: hidden;
}

/* ── Panels Generic ─────────────────────────────────────────────────────── */
.panel {
  background: var(--surface);
  backdrop-filter: var(--blur);
  -webkit-backdrop-filter: var(--blur);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: var(--shadow-md);
}

/* ── Left Panel (Upload & List) ─────────────────────────────────────────── */
.panel-section { padding: 20px; border-bottom: 1px solid var(--border); }
.panel-label { font-size: 12px; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: var(--text-faint); margin-bottom: 12px; }

.dropzone {
  position: relative; border: 2px dashed var(--border); border-radius: var(--radius-md);
  padding: 28px 20px; text-align: center; cursor: pointer; background: rgba(255,255,255,0.02);
  transition: all var(--transition);
}
.dropzone:hover { border-color: var(--text-muted); background: var(--surface-3); }
.dropzone.dragover { border-color: var(--primary); background: var(--primary-hl); transform: scale(1.02); }
.dropzone input { position: absolute; inset: 0; opacity: 0; cursor: pointer; width: 100%; height: 100%; }
.dz-icon {
  width: 44px; height: 44px; background: var(--surface-3); border-radius: 50%;
  display: flex; align-items: center; justify-content: center; margin: 0 auto 12px;
  color: var(--text-muted); transition: all var(--transition);
}
.dropzone:hover .dz-icon { color: var(--text); transform: translateY(-2px); }
.dropzone.dragover .dz-icon { background: var(--primary); color: #fff; transform: translateY(-4px); box-shadow: 0 4px 12px rgba(99,102,241,0.3); }
.dz-title { font-size: 14px; font-weight: 600; color: var(--text); margin-bottom: 4px; }
.dz-title span { color: var(--primary); }
.dz-sub { font-size: 12px; color: var(--text-muted); line-height: 1.5; }

.file-list { flex: 1; overflow-y: auto; padding: 12px; }
.file-item {
  display: flex; align-items: center; gap: 12px; padding: 10px 12px;
  border-radius: var(--radius-sm); border: 1px solid transparent; cursor: pointer;
  transition: all 0.15s ease; margin-bottom: 4px;
}
.file-item:hover { background: var(--surface-2); border-color: var(--border); }
.file-item.active { background: var(--primary-hl); border-color: var(--primary); }
.file-item.is-error { background: rgba(239, 68, 68, 0.05); border-color: rgba(239, 68, 68, 0.2); }
.file-type-badge {
  flex-shrink: 0; width: 38px; height: 38px; border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center; font-size: 10px; font-weight: 700;
  letter-spacing: .02em; text-transform: uppercase; box-shadow: var(--shadow-sm);
}

/* Badge colors (Light/Dark adaptive via opacity in hex or rgba) */
.badge-pdf   { background: rgba(239,68,68,0.15); color: #ef4444; }
.badge-word  { background: rgba(59,130,246,0.15); color: #3b82f6; }
.badge-excel { background: rgba(16,185,129,0.15); color: #10b981; }
.badge-ppt   { background: rgba(249,115,22,0.15); color: #f97316; }
.badge-image { background: rgba(168,85,247,0.15); color: #a855f7; }
.badge-audio { background: rgba(236,72,153,0.15); color: #ec4899; }
.badge-data  { background: rgba(20,184,166,0.15); color: #14b8a6; }
.badge-code  { background: rgba(99,102,241,0.15); color: #6366f1; }
.badge-other { background: var(--surface-3); color: var(--text-muted); }

.file-info { flex: 1; min-width: 0; }
.file-name { font-size: 13px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: var(--text); }
.file-size { font-size: 11px; color: var(--text-faint); margin-top: 2px; font-variant-numeric: tabular-nums; }
.file-status { flex-shrink: 0; display: flex; align-items: center; gap: 6px; }
.status-text { font-size: 11px; font-weight: 500; color: var(--text-muted); text-transform: capitalize;}
.status-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; box-shadow: 0 0 0 2px var(--surface); }
.status-dot.pending    { background: var(--text-faint); }
.status-dot.processing { background: var(--warn); animation: pulse 1s infinite alternate; box-shadow: 0 0 8px var(--warn); }
.status-dot.done       { background: var(--success); }
.status-dot.error      { background: var(--error); }
@keyframes pulse { from{opacity:0.6; transform:scale(0.8)} to{opacity:1; transform:scale(1.2)} }

.empty-list { text-align: center; padding: 48px 20px; color: var(--text-faint); font-size: 13px; }
.empty-list svg { margin: 0 auto 12px; opacity: 0.5; width: 32px; height: 32px; }

/* ── Progress ───────────────────────────────────────────────────────────── */
.progress-area { padding: 16px 20px; border-top: 1px solid var(--border); display: none; background: var(--surface-2); }
.progress-area.visible { display: block; animation: slideUp 0.3s ease; }
@keyframes slideUp { from{opacity:0; transform:translateY(10px)} to{opacity:1; transform:none} }
.progress-meta { display: flex; justify-content: space-between; font-size: 12px; font-weight: 500; color: var(--text-muted); margin-bottom: 8px; }
.progress-track { height: 6px; background: var(--surface-3); border-radius: 99px; overflow: hidden; box-shadow: inset 0 1px 2px rgba(0,0,0,0.1); }
.progress-fill { height: 100%; background: linear-gradient(90deg, var(--primary), #c084fc); border-radius: 99px; transition: width 0.4s cubic-bezier(0.4, 0, 0.2, 1); }

/* ── Panel Actions ──────────────────────────────────────────────────────── */
.panel-actions { padding: 16px 20px; border-top: 1px solid var(--border); display: flex; gap: 10px; flex-wrap: wrap; background: var(--surface); }
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  padding: 10px 16px; border-radius: var(--radius-sm); font-size: 13px; font-weight: 600;
  transition: all var(--transition); border: 1px solid transparent; white-space: nowrap; flex: 1;
}
.btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none !important; box-shadow: none !important; }
.btn-primary { background: var(--primary); color: #fff; box-shadow: 0 4px 12px rgba(99,102,241,0.25); }
.btn-primary:not(:disabled):hover { background: var(--primary-hover); transform: translateY(-1px); box-shadow: 0 6px 16px rgba(99,102,241,0.35); }
.btn-secondary { background: var(--surface-3); color: var(--text); border-color: var(--border); }
.btn-secondary:not(:disabled):hover { background: var(--surface-2); border-color: var(--text-muted); transform: translateY(-1px); }
.btn-ghost { background: transparent; color: var(--text-muted); flex: 0 0 auto; padding: 10px; }
.btn-ghost:not(:disabled):hover { background: rgba(239,68,68,0.1); color: var(--error); }

/* ── Right Panel (Preview) ──────────────────────────────────────────────── */
.preview-bar {
  height: 56px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between;
  padding: 0 20px; gap: 12px; flex-shrink: 0; background: var(--surface-2);
}
.tab-group { display: flex; gap: 4px; background: var(--surface-3); padding: 4px; border-radius: var(--radius-md); }
.tab {
  padding: 6px 16px; border-radius: var(--radius-sm); font-size: 13px; font-weight: 600; color: var(--text-muted);
  transition: all 0.2s ease;
}
.tab:hover { color: var(--text); }
.tab.active { background: var(--surface); color: var(--text); box-shadow: var(--shadow-sm); }
.preview-meta { display: none; align-items: center; gap: 10px; font-size: 12px; font-weight: 500; color: var(--text-muted); font-variant-numeric: tabular-nums; }
.preview-meta.visible { display: flex; }
.meta-sep { color: var(--border); }
.preview-controls { display: flex; gap: 8px; }

/* ── Preview Content ────────────────────────────────────────────────────── */
.preview-body { flex: 1; overflow: hidden; position: relative; background: var(--surface); }
.preview-pane { position: absolute; inset: 0; overflow-y: auto; display: none; }
.preview-pane.active { display: block; animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from{opacity:0} to{opacity:1} }

#emptyPane.active { display: flex; align-items: center; justify-content: center; }
.empty-state { text-align: center; padding: 40px; max-width: 360px; }
.empty-state-visual {
  width: 80px; height: 80px; background: var(--surface-3); border: 1px solid var(--border); border-radius: var(--radius-lg);
  display: flex; align-items: center; justify-content: center; margin: 0 auto 20px; color: var(--text-faint); box-shadow: var(--shadow-sm);
}
.empty-state h3 { font-size: 16px; font-weight: 700; color: var(--text); margin-bottom: 8px; }
.empty-state p { font-size: 14px; color: var(--text-muted); line-height: 1.6; }

#renderedPane { padding: 40px; scroll-behavior: smooth; }
.markdown-body { max-width: 820px; margin: 0 auto; font-size: 15px; line-height: 1.8; color: var(--text); }
.markdown-body h1 { font-size: 2rem; font-weight: 800; border-bottom: 2px solid var(--border); padding-bottom: 0.3em; margin: 1.5em 0 0.5em; letter-spacing: -0.02em; }
.markdown-body h2 { font-size: 1.5rem; font-weight: 700; border-bottom: 1px solid var(--border); padding-bottom: 0.3em; margin: 1.5em 0 0.5em; letter-spacing: -0.01em; }
.markdown-body h3 { font-size: 1.25rem; font-weight: 600; margin: 1.2em 0 0.5em; }
.markdown-body p { margin: 1em 0; }
.markdown-body ul, .markdown-body ol { margin: 1em 0 1em 1.5em; padding-left: 1em; }
.markdown-body li { margin: 0.3em 0; }
.markdown-body a { color: var(--primary); text-decoration: none; font-weight: 500; border-bottom: 1px solid transparent; transition: border-color 0.2s; }
.markdown-body a:hover { border-bottom-color: var(--primary); }
.markdown-body code {
  font-family: var(--font-mono); font-size: 0.85em; background: var(--surface-3); padding: 0.2em 0.4em;
  border-radius: 6px; color: var(--primary); border: 1px solid var(--border);
}
.markdown-body pre {
  background: #0d1117; /* Darker pre for better contrast even in light mode */
  border: 1px solid var(--border); border-radius: var(--radius-lg);
  padding: 20px; overflow-x: auto; margin: 1.5em 0; box-shadow: inset 0 2px 4px rgba(0,0,0,0.1);
}
.markdown-body pre code { background: none; padding: 0; border: none; color: #e6edf3; font-size: 0.9em; text-shadow: none; }
.markdown-body blockquote {
  border-left: 4px solid var(--primary); padding: 0.5em 1em; margin: 1.5em 0;
  background: var(--primary-hl); border-radius: 0 var(--radius-md) var(--radius-md) 0; color: var(--text-muted); font-style: italic;
}
.markdown-body table { border-collapse: separate; border-spacing: 0; width: 100%; margin: 1.5em 0; font-size: 0.95em; border: 1px solid var(--border); border-radius: var(--radius-sm); overflow: hidden; }
.markdown-body th { background: var(--surface-3); padding: 12px 16px; text-align: left; font-weight: 600; border-bottom: 1px solid var(--border); text-transform: uppercase; font-size: 0.85em; letter-spacing: 0.05em; color: var(--text-muted); }
.markdown-body td { padding: 12px 16px; border-bottom: 1px solid var(--border); }
.markdown-body tr:last-child td { border-bottom: none; }
.markdown-body tr:nth-child(even) td { background: rgba(0,0,0,0.02); }
[data-theme="dark"] .markdown-body tr:nth-child(even) td { background: rgba(255,255,255,0.02); }
.markdown-body hr { border: none; height: 1px; background: var(--border); margin: 2em 0; }
.markdown-body img { max-width: 100%; border-radius: var(--radius-md); box-shadow: var(--shadow-sm); margin: 1em 0; }

#rawPane.active { display: flex; flex-direction: column; padding: 0; }
#rawPane textarea {
  flex: 1; width: 100%; background: transparent; color: var(--text); border: none; outline: none; resize: none;
  padding: 30px 40px; font-family: var(--font-mono); font-size: 14px; line-height: 1.8; tab-size: 4;
}

/* ── Toasts ─────────────────────────────────────────────────────────────── */
.toast-wrap { position: fixed; bottom: 24px; right: 24px; z-index: 999; display: flex; flex-direction: column; gap: 12px; pointer-events: none; }
.toast {
  display: flex; align-items: center; gap: 12px; background: var(--surface-2); backdrop-filter: var(--blur);
  border: 1px solid var(--border); border-radius: var(--radius-md); padding: 14px 20px; font-size: 14px; font-weight: 600;
  box-shadow: var(--shadow-md); animation: toastIn 0.3s cubic-bezier(0.34, 1.56, 0.64, 1); color: var(--text); max-width: 350px; pointer-events: auto;
}
.toast.success { border-left: 4px solid var(--success); }
.toast.error   { border-left: 4px solid var(--error); }
.toast-icon { display: flex; align-items: center; justify-content: center; }
.toast.success .toast-icon { color: var(--success); }
.toast.error   .toast-icon { color: var(--error); }
@keyframes toastIn  { from{opacity:0; transform:translateX(20px) scale(0.95)} to{opacity:1; transform:none} }
@keyframes toastOut { from{opacity:1; transform:none} to{opacity:0; transform:translateX(20px) scale(0.95)} }
</style>
</head>
<body>

<div class="app-container">
  <header>
    <div class="logo">
      <div class="logo-mark">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>
          <polyline points="10 9 9 9 8 9"/>
        </svg>
      </div>
      <span class="logo-name">Mark<span>It</span>Down <span class="version-tag">Studio</span></span>
    </div>
    <div class="header-right">
      <div class="header-stats" id="headerStats">
        <div class="stat-chip" id="statTotal" title="Total archivos">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><polyline points="13 2 13 9 20 9"/></svg>
          <span id="totalNum">0</span>
        </div>
        <div class="stat-chip done" id="statDone" style="display:none" title="Completados">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
          <span id="doneNum">0</span>
        </div>
        <div class="stat-chip error" id="statError" style="display:none" title="Con errores">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
          <span id="errorNum">0</span>
        </div>
      </div>
      <div style="width: 1px; height: 24px; background: var(--border); margin: 0 4px;"></div>
      <button class="icon-btn" id="themeToggle" onclick="toggleTheme()" title="Cambiar tema" aria-label="Cambiar tema">
        <svg id="iconSun" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
        <svg id="iconMoon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:none"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
      </button>
    </div>
  </header>

  <main>
    <div class="panel panel-left">
      <div class="panel-section">
        <div class="panel-label">Importar Documentos</div>
        <div class="dropzone" id="dropzone">
          <input type="file" id="fileInput" multiple accept="*"/>
          <div class="dz-icon">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          </div>
          <div class="dz-title"><span>Sube</span> o arrastra tus archivos</div>
          <div class="dz-sub">Soporta PDF, Office, Imágenes, HTML, CSV...</div>
        </div>
      </div>

      <div class="file-list" id="fileList">
        <div class="empty-list" id="emptyList">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><polyline points="13 2 13 9 20 9"/></svg>
          <div>El área de trabajo está vacía</div>
        </div>
      </div>

      <div class="progress-area" id="progressArea">
        <div class="progress-meta">
          <span id="progressLabel">Iniciando conversión...</span>
          <span id="progressPct">0%</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" id="progressFill" style="width:0%"></div>
        </div>
      </div>

      <div class="panel-actions">
        <button class="btn btn-primary" id="convertBtn" onclick="convertAll()" disabled>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
          Convertir Todo
        </button>
        <button class="btn btn-secondary" id="zipBtn" onclick="downloadZip()" disabled>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
          Exportar ZIP
        </button>
        <button class="btn btn-ghost" onclick="clearAll()" title="Limpiar todo">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>
        </button>
      </div>
    </div>

    <div class="panel panel-right">
      <div class="preview-bar">
        <div class="tab-group">
          <button class="tab active" id="tabRendered" onclick="switchTab('rendered')">Vista Previa</button>
          <button class="tab" id="tabRaw" onclick="switchTab('raw')">Código Markdown</button>
        </div>
        <div class="preview-meta" id="previewMeta">
          <span><span id="wordCount">0</span> palabras</span>
          <span class="meta-sep">•</span>
          <span><span id="charCount">0</span> caracteres</span>
        </div>
        <div class="preview-controls">
          <button class="btn btn-secondary" id="copyBtn" onclick="copyMarkdown()" style="display:none; padding: 8px 12px;">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            Copiar
          </button>
          <button class="btn btn-primary" id="downloadBtn" onclick="downloadCurrent()" style="display:none; padding: 8px 12px;">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
            Guardar .md
          </button>
        </div>
      </div>

      <div class="preview-body">
        <div class="preview-pane active" id="emptyPane">
          <div class="empty-state">
            <div class="empty-state-visual">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="9" y1="21" x2="9" y2="9"/></svg>
            </div>
            <h3>Área de visualización</h3>
            <p>Selecciona un documento convertido de la lista lateral para revisar el código Markdown generado o su vista previa enriquecida.</p>
          </div>
        </div>
        <div class="preview-pane" id="renderedPane">
          <div class="markdown-body" id="renderedContent"></div>
        </div>
        <div class="preview-pane" id="rawPane">
          <textarea id="rawContent" readonly spellcheck="false" placeholder="El código Markdown aparecerá aquí..."></textarea>
        </div>
      </div>
    </div>
  </main>
</div>

<div class="toast-wrap" id="toastWrap"></div>

<script>
const state = { files: [], activeId: null, activeTab: 'rendered' };

(function initTheme() {
  const dark = matchMedia('(prefers-color-scheme:dark)').matches;
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  syncThemeIcon(dark);
})();

function syncThemeIcon(isDark) {
  document.getElementById('iconSun').style.display  = isDark ? 'none' : 'block';
  document.getElementById('iconMoon').style.display = isDark ? 'block' : 'none';
  const hl = document.getElementById('hljs-theme');
  if (hl) hl.href = isDark
    ? 'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css'
    : 'https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css';
}

function toggleTheme() {
  const isDark = document.documentElement.dataset.theme === 'dark';
  document.documentElement.dataset.theme = isDark ? 'light' : 'dark';
  syncThemeIcon(!isDark);
}

function getFileBadge(name) {
  const ext = name.split('.').pop().toLowerCase();
  const map = {
    pdf:'PDF,badge-pdf', doc:'DOC,badge-word', docx:'DOCX,badge-word',
    xls:'XLS,badge-excel', xlsx:'XLSX,badge-excel', csv:'CSV,badge-data', tsv:'TSV,badge-data',
    ppt:'PPT,badge-ppt', pptx:'PPTX,badge-ppt',
    jpg:'JPG,badge-image', jpeg:'JPG,badge-image', png:'PNG,badge-image',
    gif:'GIF,badge-image', webp:'WEBP,badge-image', bmp:'BMP,badge-image',
    mp3:'MP3,badge-audio', wav:'WAV,badge-audio', m4a:'M4A,badge-audio',
    ogg:'OGG,badge-audio', flac:'FLAC,badge-audio',
    html:'HTML,badge-code', htm:'HTM,badge-code',
    json:'JSON,badge-data', xml:'XML,badge-data',
    zip:'ZIP,badge-other', ipynb:'IPYNB,badge-code',
    msg:'MSG,badge-other', eml:'EML,badge-other',
    txt:'TXT,badge-other', md:'MD,badge-code', rst:'RST,badge-other', rtf:'RTF,badge-other',
  };
  const v = map[ext] || (ext.toUpperCase().slice(0,4) + ',badge-other');
  const i = v.indexOf(',');
  return [v.slice(0,i), v.slice(i+1)];
}

function fmtSize(b) {
  if (b < 1024) return b + ' B';
  if (b < 1048576) return (b/1024).toFixed(1) + ' KB';
  return (b/1048576).toFixed(1) + ' MB';
}

const dz = document.getElementById('dropzone');
const fi = document.getElementById('fileInput');
dz.addEventListener('dragover',  e => { e.preventDefault(); dz.classList.add('dragover'); });
dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
dz.addEventListener('drop', e => { e.preventDefault(); dz.classList.remove('dragover'); addFiles([...e.dataTransfer.files]); });
fi.addEventListener('change', () => { addFiles([...fi.files]); fi.value = ''; });

function addFiles(files) {
  let added = 0;
  files.forEach(f => {
    if (state.files.some(x => x.name === f.name && x.size === f.size)) return;
    state.files.push({ id: Date.now()+Math.random(), file:f, name:f.name, size:f.size, status:'pending', markdown:null, error:null });
    added++;
  });
  if (added) { renderFileList(); updateButtons(); }
}

function renderFileList() {
  const wrap = document.getElementById('fileList');
  if (!state.files.length) {
    wrap.innerHTML = `<div class="empty-list"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><polyline points="13 2 13 9 20 9"/></svg><div>El área de trabajo está vacía</div></div>`;
    return;
  }
  wrap.innerHTML = state.files.map(f => {
    const [label, cls] = getFileBadge(f.name);
    const active = f.id === state.activeId ? ' active' : '';
    const errCls = f.status === 'error' ? ' is-error' : '';
    const statusText = {pending:'pendiente', processing:'procesando...', done:'completado', error:'error'}[f.status];
    return `<div class="file-item${active}${errCls}" onclick="selectFile('${f.id}')">
      <div class="file-type-badge ${cls}">${label}</div>
      <div class="file-info">
        <div class="file-name" title="${f.name}">${f.name}</div>
        <div class="file-size">${fmtSize(f.size)}</div>
      </div>
      <div class="file-status">
        <span class="status-text">${statusText}</span>
        <div class="status-dot ${f.status}"></div>
      </div>
    </div>`;
  }).join('');
  
  const total = state.files.length;
  const done  = state.files.filter(f => f.status === 'done').length;
  const errs  = state.files.filter(f => f.status === 'error').length;
  const hs = document.getElementById('headerStats');
  hs.classList.toggle('visible', total > 0);
  document.getElementById('totalNum').textContent = total;
  document.getElementById('doneNum').textContent  = done;
  document.getElementById('errorNum').textContent = errs;
  document.getElementById('statDone').style.display  = done ? 'flex' : 'none';
  document.getElementById('statError').style.display = errs ? 'flex' : 'none';
}

function selectFile(id) {
  state.activeId = id;
  renderFileList();
  const f = state.files.find(x => x.id == id);
  if (f && f.markdown) showPreview(f.markdown);
  else if (f && f.error) showError(f.error);
  else clearPreview();
}

async function convertAll() {
  const pending = state.files.filter(f => f.status !== 'done');
  if (!pending.length) return;
  document.getElementById('convertBtn').disabled = true;
  const progArea = document.getElementById('progressArea');
  progArea.classList.add('visible');
  let done = 0;
  
  for (const f of pending) {
    f.status = 'processing';
    renderFileList();
    document.getElementById('progressLabel').textContent = `Convirtiendo: ${f.name}`;
    try {
      const fd = new FormData();
      fd.append('file', f.file, f.name);
      const res  = await fetch('/api/convert', { method:'POST', body:fd });
      const data = await res.json();
      if (data.error) { f.status='error'; f.error=data.error; toast('Fallo al convertir: '+f.name,'error'); }
      else            { f.status='done';  f.markdown=data.markdown; toast('Éxito: '+f.name,'success'); }
    } catch(e) { f.status='error'; f.error=e.message; toast('Error de red: '+f.name,'error'); }
    done++;
    const pct = Math.round((done/pending.length)*100);
    document.getElementById('progressFill').style.width = pct+'%';
    document.getElementById('progressPct').textContent  = pct+'%';
    renderFileList();
    if (f.status==='done' && !state.activeId) selectFile(f.id);
  }
  
  setTimeout(() => progArea.classList.remove('visible'), 1000);
  document.getElementById('convertBtn').disabled = false;
  updateButtons();
}

function showPreview(mdText) {
  setPanes(state.activeTab === 'rendered' ? 'rendered' : 'raw');
  document.getElementById('rawContent').value      = mdText;
  document.getElementById('renderedContent').innerHTML = marked.parse(mdText);
  document.querySelectorAll('#renderedContent pre code').forEach(el => hljs.highlightElement(el));
  const words = mdText.trim().split(/\s+/).filter(Boolean).length;
  document.getElementById('wordCount').textContent = words.toLocaleString();
  document.getElementById('charCount').textContent = mdText.length.toLocaleString();
  document.getElementById('previewMeta').classList.add('visible');
  document.getElementById('copyBtn').style.display     = 'inline-flex';
  document.getElementById('downloadBtn').style.display = 'inline-flex';
}

function showError(err) {
  setPanes('raw');
  document.getElementById('rawContent').value = '# Error de conversión\n\n```\n'+err+'\n```';
  document.getElementById('previewMeta').classList.remove('visible');
  document.getElementById('copyBtn').style.display     = 'none';
  document.getElementById('downloadBtn').style.display = 'none';
}

function clearPreview() {
  setPanes('empty');
  document.getElementById('previewMeta').classList.remove('visible');
  document.getElementById('copyBtn').style.display     = 'none';
  document.getElementById('downloadBtn').style.display = 'none';
}

function setPanes(active) {
  document.getElementById('emptyPane').classList.toggle('active',    active==='empty');
  document.getElementById('renderedPane').classList.toggle('active', active==='rendered');
  document.getElementById('rawPane').classList.toggle('active',      active==='raw');
}

function switchTab(tab) {
  state.activeTab = tab;
  document.getElementById('tabRendered').classList.toggle('active', tab==='rendered');
  document.getElementById('tabRaw').classList.toggle('active',      tab==='raw');
  const f = state.files.find(x => x.id === state.activeId);
  if (!f || !f.markdown) return;
  document.getElementById('renderedPane').classList.toggle('active', tab==='rendered');
  document.getElementById('rawPane').classList.toggle('active',      tab==='raw');
}

function downloadCurrent() {
  const f = state.files.find(x => x.id === state.activeId);
  if (!f || !f.markdown) return;
  const blob = new Blob([f.markdown], {type:'text/markdown'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = f.name.replace(/\.[^.]+$/, '')+'.md';
  a.click();
}

async function downloadZip() {
  const done = state.files.filter(f => f.status==='done');
  if (!done.length) return;
  const payload = done.map(f => ({name: f.name.replace(/\.[^.]+$/,'')+'.md', content: f.markdown}));
  const res = await fetch('/api/download-zip', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({files:payload}),
  });
  const blob = await res.blob();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'markitdown_export.zip';
  a.click();
}

function copyMarkdown() {
  const f = state.files.find(x => x.id === state.activeId);
  if (!f || !f.markdown) return;
  navigator.clipboard.writeText(f.markdown).then(() => toast('Copiado al portapapeles','success'));
}

function clearAll() {
  state.files = []; state.activeId = null;
  renderFileList(); clearPreview(); updateButtons();
  document.getElementById('headerStats').classList.remove('visible');
}

function updateButtons() {
  const hasPending = state.files.some(f => f.status !== 'done');
  const hasDone    = state.files.some(f => f.status === 'done');
  document.getElementById('convertBtn').disabled = !state.files.length || !hasPending;
  document.getElementById('zipBtn').disabled     = !hasDone;
}

function toast(msg, type='success') {
  const wrap = document.getElementById('toastWrap');
  const el   = document.createElement('div');
  el.className = `toast ${type}`;
  
  const icon = type === 'success' 
    ? `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>`
    : `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>`;
    
  el.innerHTML = `<div class="toast-icon">${icon}</div><span>${msg}</span>`;
  wrap.appendChild(el);
  setTimeout(() => {
    el.style.animation = 'toastOut 0.3s cubic-bezier(0.34, 1.56, 0.64, 1) forwards';
    setTimeout(() => el.remove(), 300);
  }, 3500);
}

marked.setOptions({ breaks:true, gfm:true });
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        return jsonify({"error": "No se proporcionó archivo"}), 400

    f = request.files["file"]
    suffix = Path(f.filename).suffix.lower() or ".bin"

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            f.save(tmp.name)
            tmp_path = tmp.name

        result = md.convert(tmp_path)
        os.unlink(tmp_path)

        return jsonify({"markdown": result.text_content, "title": result.title or ""})
    except Exception as e:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
        return jsonify({"error": str(e), "trace": traceback.format_exc()}), 500


@app.route("/api/download-zip", methods=["POST"])
def download_zip():
    data = request.get_json()
    files = data.get("files", [])

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for item in files:
            zf.writestr(item["name"], item["content"])
    buf.seek(0)

    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name="markitdown_export.zip",
    )


if __name__ == "__main__":
    print("\n  MarkItDown Studio · http://localhost:5001\n")
    app.run(host="127.0.0.1", port=5002, debug=False) # <--- Cambiamos el puerto aquí