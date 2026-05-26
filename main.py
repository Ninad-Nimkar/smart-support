import os
from contextlib import asynccontextmanager
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from openai import OpenAI, OpenAIError
from pydantic import BaseModel, Field


load_dotenv()

DEFAULT_COMPANY_NAME = ""
DEFAULT_BOT_NAME = "Support Assistant"
DEFAULT_WELCOME_MESSAGE = "Hello! How can I help you today?"
FALLBACK_REPLY = "I don't have information on that, please contact support directly"
EMPTY_KB_REPLY = "No knowledge base loaded. Please add your product info in the Owner Panel."


HTML_PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Support Assistant</title>
  <style>
    :root {
      --amazon-orange: #FF9900;
      --amazon-orange-hover: #E68A00;
      --amazon-dark: #131921;
      --sidebar: #1A2634;
      --sidebar-input: #0F1923;
      --page-bg: #F3F3F3;
      --chat-bg: #FFFFFF;
      --bot-border: #E7E7E7;
      --text: #1B1F23;
      --muted: #6B7280;
      --muted-on-dark: #B8C2CC;
      --success: #22C55E;
      --warning: #FFD814;
      --shadow: 0 6px 16px rgba(17, 24, 39, 0.08);
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      min-height: 100vh;
      background: var(--page-bg);
      color: var(--text);
      font-family: "Amazon Ember", "Segoe UI", Arial, sans-serif;
    }

    button,
    input,
    textarea {
      font: inherit;
    }

    button {
      border: 0;
      cursor: pointer;
      font-weight: 700;
      transition: background 0.16s ease, border-color 0.16s ease, color 0.16s ease, transform 0.16s ease;
    }

    button:disabled {
      cursor: not-allowed;
      opacity: 0.62;
    }

    .shell {
      min-height: 100vh;
      display: grid;
      grid-template-columns: 340px minmax(0, 1fr);
      background: var(--page-bg);
      overflow: hidden;
    }

    .shell.collapsed {
      grid-template-columns: 0 minmax(0, 1fr);
    }

    .owner-panel {
      min-width: 0;
      height: 100vh;
      display: grid;
      grid-template-rows: auto 1fr;
      background: var(--sidebar);
      color: #fff;
      border-right: 1px solid rgba(255, 255, 255, 0.08);
      transition: margin-left 0.22s ease;
      z-index: 3;
    }

    .shell.collapsed .owner-panel {
      margin-left: -340px;
    }

    .owner-header {
      min-height: 64px;
      padding: 14px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      background: var(--amazon-dark);
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }

    .owner-title,
    .brand-title {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }

    h1,
    h2 {
      margin: 0;
      line-height: 1.2;
      overflow-wrap: anywhere;
    }

    h1 {
      font-size: 1rem;
      color: #fff;
    }

    h2 {
      font-size: 1rem;
      color: #fff;
    }

    .subtext {
      margin-top: 3px;
      color: var(--muted-on-dark);
      font-size: 0.82rem;
    }

    .collapse-button,
    .owner-tab {
      background: rgba(255, 153, 0, 0.12);
      color: var(--amazon-orange);
      border: 1px solid rgba(255, 153, 0, 0.5);
    }

    .collapse-button {
      width: 32px;
      height: 32px;
      border-radius: 8px;
      font-size: 1.25rem;
      line-height: 1;
      flex: 0 0 auto;
    }

    .owner-tab {
      position: fixed;
      left: 0;
      top: 50%;
      transform: translateY(-50%);
      z-index: 4;
      min-height: 88px;
      padding: 10px 7px;
      border-radius: 0 8px 8px 0;
      writing-mode: vertical-rl;
      text-orientation: mixed;
      display: none;
      background: var(--amazon-dark);
    }

    .shell.collapsed .owner-tab {
      display: block;
    }

    .owner-form {
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      overflow-y: auto;
    }

    label {
      display: grid;
      gap: 6px;
      color: #DDE5EE;
      font-weight: 650;
      font-size: 0.88rem;
      text-transform: none;
    }

    input,
    textarea {
      width: 100%;
      border: 1px solid rgba(255, 255, 255, 0.12);
      border-radius: 6px;
      background: var(--sidebar-input);
      color: #fff;
      font-size: 0.92rem;
      font-weight: 400;
      outline: none;
    }

    input::placeholder,
    textarea::placeholder {
      color: #7F8A96;
    }

    input {
      height: 40px;
      padding: 0 11px;
    }

    textarea {
      min-height: 175px;
      padding: 11px;
      resize: vertical;
      line-height: 1.45;
    }

    input:focus,
    textarea:focus {
      border-color: var(--amazon-orange);
      box-shadow: 0 0 0 3px rgba(255, 153, 0, 0.22);
    }

    .save-area {
      display: grid;
      gap: 8px;
    }

    .save-row {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .unsaved-badge {
      display: none;
      align-items: center;
      min-height: 28px;
      padding: 0 10px;
      border-radius: 999px;
      background: var(--warning);
      color: #211A00;
      font-size: 0.78rem;
      font-weight: 800;
      white-space: nowrap;
    }

    .unsaved-badge.visible {
      display: inline-flex;
    }

    .primary-button,
    .secondary-button,
    .empty-button,
    .send-button {
      min-height: 42px;
      border-radius: 6px;
      padding: 0 16px;
    }

    .primary-button {
      width: 100%;
      background: var(--amazon-orange);
      color: #111827;
    }

    .primary-button:hover,
    .send-button:hover,
    .empty-button:hover {
      background: var(--amazon-orange-hover);
    }

    .secondary-button {
      width: 100%;
      background: transparent;
      color: var(--amazon-orange);
      border: 1px solid var(--amazon-orange);
    }

    .secondary-button:hover {
      background: rgba(255, 153, 0, 0.12);
    }

    .knowledge-actions {
      display: grid;
      grid-template-columns: 1fr;
      gap: 8px;
      margin-top: 8px;
    }

    .file-input {
      display: none;
    }

    .toast {
      position: fixed;
      top: 18px;
      left: 50%;
      z-index: 10;
      transform: translate(-50%, -14px);
      opacity: 0;
      pointer-events: none;
      padding: 11px 15px;
      border-radius: 8px;
      background: #067D62;
      color: #fff;
      font-weight: 800;
      box-shadow: var(--shadow);
      transition: opacity 0.18s ease, transform 0.18s ease;
    }

    .toast.visible {
      opacity: 1;
      transform: translate(-50%, 0);
    }

    .chat-panel {
      min-width: 0;
      height: 100vh;
      display: grid;
      grid-template-rows: auto minmax(0, 1fr) auto;
      background: var(--page-bg);
    }

    .chat-header {
      min-height: 64px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 12px 22px;
      background: var(--amazon-dark);
      box-shadow: 0 1px 4px rgba(0, 0, 0, 0.12);
      z-index: 2;
    }

    .status {
      display: flex;
      align-items: center;
      gap: 8px;
      color: #E5E7EB;
      font-size: 0.9rem;
      white-space: nowrap;
    }

    .status-dot {
      width: 9px;
      height: 9px;
      border-radius: 999px;
      background: var(--success);
      box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.16);
    }

    .messages-shell {
      min-height: 0;
      padding: 16px;
      overflow: hidden;
    }

    .messages-card {
      height: 100%;
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 12px;
      overflow-y: auto;
      padding: 18px;
      background: var(--chat-bg);
      border: 1px solid #E9E9E9;
      border-radius: 8px;
      box-shadow: none;
      scroll-behavior: smooth;
    }

    .message {
      display: flex;
      align-items: flex-end;
      gap: 10px;
      max-width: min(78%, 790px);
    }

    .message.user {
      align-self: flex-end;
      flex-direction: row-reverse;
    }

    .avatar {
      width: 30px;
      height: 30px;
      display: grid;
      place-items: center;
      flex: 0 0 auto;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 800;
      letter-spacing: 0;
    }

    .message.assistant .avatar,
    .typing .avatar {
      background: var(--amazon-orange);
      color: #111827;
    }

    .message.user .avatar {
      width: 40px;
      background: var(--amazon-dark);
      color: #fff;
      font-size: 0.72rem;
    }

    .bubble-wrap {
      display: grid;
      gap: 5px;
      min-width: 0;
    }

    .bubble {
      padding: 11px 13px;
      border-radius: 8px;
      background: #fff;
      border: 1px solid var(--bot-border);
      color: var(--text);
      line-height: 1.5;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      box-shadow: 0 3px 10px rgba(17, 24, 39, 0.04);
    }

    .message.user .bubble {
      background: var(--amazon-orange);
      border-color: var(--amazon-orange);
      color: #fff;
    }

    .message.welcome {
      max-width: min(86%, 900px);
    }

    .message.welcome .bubble {
      border-left: 4px solid var(--amazon-orange);
      padding: 13px 14px;
      background: #FFFBF2;
    }

    .timestamp {
      color: var(--muted);
      font-size: 0.73rem;
    }

    .message.user .timestamp {
      text-align: right;
    }

    .typing {
      display: none;
      align-items: flex-end;
      gap: 10px;
      max-width: min(78%, 790px);
    }

    .typing.visible {
      display: flex;
    }

    .dots {
      display: flex;
      gap: 6px;
      padding: 12px 14px;
      border-radius: 8px;
      background: #fff;
      border: 1px solid var(--bot-border);
      box-shadow: 0 3px 10px rgba(17, 24, 39, 0.04);
    }

    .dot {
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--amazon-orange);
      animation: bounce 1s infinite ease-in-out;
    }

    .dot:nth-child(2) {
      animation-delay: 0.14s;
    }

    .dot:nth-child(3) {
      animation-delay: 0.28s;
    }

    @keyframes bounce {
      0%, 80%, 100% {
        opacity: 0.35;
        transform: translateY(0);
      }
      40% {
        opacity: 1;
        transform: translateY(-4px);
      }
    }

    .empty-state {
      margin: auto;
      max-width: 460px;
      display: none;
      place-items: center;
      gap: 10px;
      text-align: center;
      color: var(--text);
      padding: 32px 20px;
    }

    .empty-state.visible {
      display: grid;
    }

    .warning-icon {
      width: 54px;
      height: 54px;
      display: grid;
      place-items: center;
      border-radius: 999px;
      background: rgba(255, 153, 0, 0.14);
      color: var(--amazon-orange);
    }

    .empty-title {
      margin-top: 4px;
      font-weight: 800;
      font-size: 1.08rem;
    }

    .empty-copy,
    .empty-note {
      color: var(--muted);
      line-height: 1.45;
    }

    .empty-note {
      font-size: 0.88rem;
    }

    .empty-button {
      margin-top: 8px;
      background: var(--amazon-orange);
      color: #111827;
    }

    .input-area {
      background: #fff;
      border-top: 1px solid #E5E7EB;
      padding: 12px 18px 10px;
    }

    .chat-form {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      align-items: end;
      gap: 12px;
      max-width: 1120px;
      margin: 0 auto;
    }

    .chat-input {
      min-height: 44px;
      max-height: 132px;
      padding: 11px 14px;
      resize: none;
      line-height: 1.4;
      border-radius: 999px;
      border: 1px solid #D5D9D9;
      background: #fff;
      color: var(--text);
    }

    .chat-input:focus {
      border-color: var(--amazon-orange);
      box-shadow: 0 0 0 3px rgba(255, 153, 0, 0.24);
    }

    .send-button {
      width: 64px;
      height: 44px;
      border-radius: 999px;
      background: var(--amazon-orange);
      color: #fff;
      font-size: 1.35rem;
      line-height: 1;
    }

    .footer {
      max-width: 1120px;
      margin: 8px auto 0;
      color: var(--muted);
      font-size: 0.78rem;
      text-align: center;
    }

    @media (max-width: 900px) {
      .shell {
        grid-template-columns: minmax(300px, 84vw) minmax(0, 1fr);
      }

      .shell.collapsed {
        grid-template-columns: 0 minmax(0, 1fr);
      }

      .shell.collapsed .owner-panel {
        margin-left: min(-300px, -84vw);
      }

      .message,
      .typing {
        max-width: 90%;
      }
    }

    @media (max-width: 640px) {
      .shell {
        width: 200vw;
        grid-template-columns: 100vw 100vw;
        transition: transform 0.22s ease;
      }

      .shell.collapsed {
        grid-template-columns: 100vw 100vw;
        transform: translateX(-100vw);
      }

      .shell.collapsed .owner-panel {
        margin-left: 0;
      }

      .owner-header,
      .chat-header {
        min-height: 72px;
        padding: 14px 16px;
      }

      .status {
        font-size: 0.82rem;
      }

      .owner-form {
        padding: 16px;
      }

      textarea {
        min-height: 220px;
      }

      .messages-shell {
        padding: 12px;
      }

      .messages-card {
        padding: 14px;
      }

      .message,
      .typing,
      .message.welcome {
        max-width: 96%;
      }

      .input-area {
        padding: 12px;
      }

      .chat-form {
        grid-template-columns: minmax(0, 1fr) 56px;
      }

      .send-button {
        width: 56px;
      }
    }
  </style>
</head>
<body>
  <div id="toast" class="toast" role="status" aria-live="polite">Saved successfully</div>
  <main id="shell" class="shell">
    <aside class="owner-panel" aria-label="Owner configuration panel">
      <header class="owner-header">
        <div class="owner-title">
          <div>
            <h1>Owner Panel</h1>
            <div class="subtext">Support knowledge and settings</div>
          </div>
        </div>
        <button id="collapse-button" class="collapse-button" type="button" aria-label="Collapse owner panel">‹</button>
      </header>

      <section class="owner-form">
        <label>
          Product Knowledge Base
          <textarea id="knowledge-input" placeholder="Paste your product info, FAQs, terms, pricing, and policies here."></textarea>
          <span class="knowledge-actions">
            <button id="upload-button" class="secondary-button" type="button">Upload TXT/MD</button>
            <input id="knowledge-file-input" class="file-input" type="file" accept=".txt,.md,text/plain,text/markdown" />
          </span>
        </label>

        <label>
          Company Name
          <input id="company-input" type="text" placeholder="Company name" />
        </label>

        <label>
          Bot Name
          <input id="bot-input" type="text" placeholder="Support Assistant" />
        </label>

        <label>
          Welcome Message
          <input id="welcome-input" type="text" placeholder="Hello! How can I help you today?" />
        </label>

        <div class="save-area">
          <div class="save-row">
            <button id="save-button" class="primary-button" type="button">Save & Apply</button>
            <span id="unsaved-badge" class="unsaved-badge">Unsaved changes</span>
          </div>
        </div>
      </section>
    </aside>

    <button id="owner-tab" class="owner-tab" type="button">Owner Panel</button>

    <section class="chat-panel" aria-label="Customer chat panel">
      <header class="chat-header">
        <div class="brand-title">
          <div>
            <h2 id="chat-title">Support Assistant</h2>
            <div class="subtext">Customer Support</div>
          </div>
        </div>
        <div class="status" aria-label="Online status"><span class="status-dot"></span>Online</div>
      </header>

      <section class="messages-shell">
        <div id="messages" class="messages-card" aria-live="polite">
          <div id="empty-state" class="empty-state">
            <div class="warning-icon" aria-hidden="true">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
                <path d="M12 3 2.8 20h18.4L12 3Z" stroke="currentColor" stroke-width="2" stroke-linejoin="round"></path>
                <path d="M12 9v5" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
                <path d="M12 17.5h.01" stroke="currentColor" stroke-width="3" stroke-linecap="round"></path>
              </svg>
            </div>
            <div class="empty-title">Knowledge Base Empty</div>
            <div class="empty-copy">Add your product documentation in the Owner Panel to activate the bot.</div>
            <div class="empty-note">No knowledge base loaded. Please add your product info in the Owner Panel.</div>
            <button id="open-owner-button" class="empty-button" type="button">Open Owner Panel →</button>
          </div>

          <div id="typing" class="typing" aria-hidden="true">
            <div id="typing-avatar" class="avatar">S</div>
            <div class="dots">
              <span class="dot"></span>
              <span class="dot"></span>
              <span class="dot"></span>
            </div>
          </div>
        </div>
      </section>

      <section class="input-area">
        <form id="chat-form" class="chat-form">
          <textarea id="message-input" class="chat-input" rows="1" placeholder="Ask a support question..." autocomplete="off" required></textarea>
          <button id="send-button" class="send-button" type="submit" aria-label="Send message">→</button>
        </form>
        <footer id="powered-footer" class="footer">Powered by Support Bot</footer>
      </section>
    </section>
  </main>

  <script>
    const defaultConfig = {
      knowledge_base: "",
      company_name: "",
      bot_name: "Support Assistant",
      welcome_message: "Hello! How can I help you today?"
    };

    const shell = document.getElementById("shell");
    const collapseButton = document.getElementById("collapse-button");
    const ownerTab = document.getElementById("owner-tab");
    const openOwnerButton = document.getElementById("open-owner-button");
    const toast = document.getElementById("toast");
    const knowledgeInput = document.getElementById("knowledge-input");
    const companyInput = document.getElementById("company-input");
    const botInput = document.getElementById("bot-input");
    const welcomeInput = document.getElementById("welcome-input");
    const saveButton = document.getElementById("save-button");
    const uploadButton = document.getElementById("upload-button");
    const knowledgeFileInput = document.getElementById("knowledge-file-input");
    const unsavedBadge = document.getElementById("unsaved-badge");
    const chatTitle = document.getElementById("chat-title");
    const poweredFooter = document.getElementById("powered-footer");
    const form = document.getElementById("chat-form");
    const input = document.getElementById("message-input");
    const sendButton = document.getElementById("send-button");
    const messages = document.getElementById("messages");
    const emptyState = document.getElementById("empty-state");
    const typing = document.getElementById("typing");
    const typingAvatar = document.getElementById("typing-avatar");

    let activeConfig = { ...defaultConfig };
    let history = [];
    let hasUnsavedChanges = false;

    function firstLetter(value) {
      const clean = value.trim();
      return clean ? clean[0].toUpperCase() : "S";
    }

    function currentTime() {
      return new Intl.DateTimeFormat([], { hour: "2-digit", minute: "2-digit" }).format(new Date());
    }

    function getCurrentConfig() {
      return {
        knowledge_base: knowledgeInput.value.trim(),
        company_name: companyInput.value.trim(),
        bot_name: botInput.value.trim(),
        welcome_message: welcomeInput.value.trim()
      };
    }

    function setFormValues(config) {
      knowledgeInput.value = config.knowledge_base || "";
      companyInput.value = config.company_name || "";
      botInput.value = config.bot_name || "";
      welcomeInput.value = config.welcome_message || "";
    }

    function normalizeConfig(config) {
      return {
        knowledge_base: config.knowledge_base || "",
        company_name: config.company_name || "",
        bot_name: config.bot_name || defaultConfig.bot_name,
        welcome_message: config.welcome_message || defaultConfig.welcome_message
      };
    }

    function updateChrome(config) {
      activeConfig = normalizeConfig(config);
      chatTitle.textContent = activeConfig.bot_name;
      typingAvatar.textContent = firstLetter(activeConfig.bot_name);
      const company = activeConfig.company_name || "Support";
      poweredFooter.textContent = `Powered by ${company} Support Bot`;
      emptyState.classList.toggle("visible", !activeConfig.knowledge_base.trim());
    }

    function scrollToBottom() {
      messages.scrollTop = messages.scrollHeight;
    }

    function showToast(message, isError = false) {
      toast.textContent = message;
      toast.style.background = isError ? "#B12704" : "#067D62";
      toast.classList.add("visible");
      window.setTimeout(() => toast.classList.remove("visible"), 1800);
    }

    function setUnsaved(value) {
      hasUnsavedChanges = value;
      unsavedBadge.classList.toggle("visible", value);
    }

    function clearMessages() {
      [...messages.querySelectorAll(".message")].forEach((node) => node.remove());
    }

    function resetChat() {
      history = [];
      clearMessages();
      updateChrome(activeConfig);
      if (activeConfig.knowledge_base.trim()) {
        addMessage("assistant", activeConfig.welcome_message, false, true);
      }
    }

    function addMessage(role, content, store = true, isWelcome = false) {
      const row = document.createElement("div");
      row.className = `message ${role}${isWelcome ? " welcome" : ""}`;

      const avatar = document.createElement("div");
      avatar.className = "avatar";
      avatar.textContent = role === "user" ? "You" : firstLetter(activeConfig.bot_name);

      const wrap = document.createElement("div");
      wrap.className = "bubble-wrap";

      const bubble = document.createElement("div");
      bubble.className = "bubble";
      bubble.textContent = content;

      const timestamp = document.createElement("div");
      timestamp.className = "timestamp";
      timestamp.textContent = currentTime();

      wrap.appendChild(bubble);
      wrap.appendChild(timestamp);
      row.appendChild(avatar);
      row.appendChild(wrap);
      messages.insertBefore(row, typing);

      if (store) {
        history.push({ role, content });
      }

      scrollToBottom();
    }

    function setLoading(isLoading) {
      sendButton.disabled = isLoading;
      input.disabled = isLoading;
      typing.classList.toggle("visible", isLoading);
      typing.setAttribute("aria-hidden", String(!isLoading));
      scrollToBottom();
    }

    function autosizeInput() {
      input.style.height = "auto";
      input.style.height = `${Math.min(input.scrollHeight, 132)}px`;
    }

    async function syncConfig(showSaved) {
      const config = getCurrentConfig();
      const response = await fetch("/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config)
      });
      const saved = await response.json();
      if (!response.ok) {
        throw new Error(saved.detail || "Unable to save configuration.");
      }
      setFormValues(saved);
      updateChrome(saved);
      setUnsaved(false);
      if (showSaved) {
        resetChat();
        showToast("Saved successfully");
      }
      return saved;
    }

    async function sendMessage() {
      const message = input.value.trim();
      if (!message) return;

      const latestConfig = getCurrentConfig();
      updateChrome(latestConfig);
      addMessage("user", message);
      input.value = "";
      autosizeInput();
      setLoading(true);

      try {
        const syncedConfig = await syncConfig(false);
        const response = await fetch("/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message,
            history: history.slice(0, -1),
            config: syncedConfig
          })
        });
        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.detail || "The support assistant is unavailable.");
        }
        addMessage("assistant", data.reply);
      } catch (error) {
        addMessage("assistant", error.message || "Something went wrong. Please try again.");
      } finally {
        setLoading(false);
        input.focus();
      }
    }

    function openOwnerPanel() {
      shell.classList.remove("collapsed");
      knowledgeInput.focus();
    }

    function loadKnowledgeFile(file) {
      if (!file) return;

      const name = file.name.toLowerCase();
      if (!name.endsWith(".txt") && !name.endsWith(".md")) {
        showToast("Please choose a .txt or .md file", true);
        knowledgeFileInput.value = "";
        return;
      }

      const reader = new FileReader();
      reader.addEventListener("load", () => {
        knowledgeInput.value = String(reader.result || "").trim();
        updateChrome(getCurrentConfig());
        resetChat();
        setUnsaved(true);
        showToast(`Loaded ${file.name}`);
        knowledgeFileInput.value = "";
      });
      reader.addEventListener("error", () => {
        showToast("Unable to read that file", true);
        knowledgeFileInput.value = "";
      });
      reader.readAsText(file);
    }

    [knowledgeInput, companyInput, botInput, welcomeInput].forEach((field) => {
      field.addEventListener("input", () => {
        setUnsaved(true);
        updateChrome(getCurrentConfig());
      });
    });

    collapseButton.addEventListener("click", () => {
      shell.classList.add("collapsed");
    });

    ownerTab.addEventListener("click", openOwnerPanel);
    openOwnerButton.addEventListener("click", openOwnerPanel);

    uploadButton.addEventListener("click", () => {
      knowledgeFileInput.click();
    });

    knowledgeFileInput.addEventListener("change", () => {
      loadKnowledgeFile(knowledgeFileInput.files[0]);
    });

    saveButton.addEventListener("click", () => {
      saveButton.disabled = true;
      syncConfig(true)
        .catch((error) => showToast(error.message || "Unable to save", true))
        .finally(() => {
          saveButton.disabled = false;
        });
    });

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      sendMessage();
    });

    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        form.requestSubmit();
      }
    });

    input.addEventListener("input", autosizeInput);

    setFormValues(defaultConfig);
    updateChrome(defaultConfig);
    resetChat();
    syncConfig(false).catch((error) => showToast(error.message || "Unable to sync configuration", true));
  </script>
</body>
</html>
"""


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class BotConfig(BaseModel):
    knowledge_base: str = ""
    company_name: str = DEFAULT_COMPANY_NAME
    bot_name: str = DEFAULT_BOT_NAME
    welcome_message: str = DEFAULT_WELCOME_MESSAGE


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)
    config: BotConfig


class ChatResponse(BaseModel):
    reply: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.bot_config = BotConfig()
    yield


app = FastAPI(title="Universal Support Chatbot", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def clean_config(config: BotConfig) -> BotConfig:
    return BotConfig(
        knowledge_base=config.knowledge_base.strip(),
        company_name=config.company_name.strip(),
        bot_name=config.bot_name.strip() or DEFAULT_BOT_NAME,
        welcome_message=config.welcome_message.strip() or DEFAULT_WELCOME_MESSAGE,
    )


def build_system_prompt(config: BotConfig) -> str:
    company = config.company_name or "this company"
    return (
        f"You are {config.bot_name}, a helpful support assistant for {company}. "
        "Use ONLY the following documentation to answer questions. "
        "Do not make anything up. "
        "Use the conversation history only to understand follow-up questions, not as a source of facts. "
        f"Documentation: {config.knowledge_base}\n\n"
        f"If the answer is not explicitly in the documentation, reply exactly: \"{FALLBACK_REPLY}\""
    )


def get_openai_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_key_here":
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured.")
    return OpenAI(api_key=api_key)


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    return HTMLResponse(HTML_PAGE)


@app.get("/config", response_model=BotConfig)
async def get_config() -> BotConfig:
    return app.state.bot_config


@app.post("/config", response_model=BotConfig)
async def save_config(config: BotConfig) -> BotConfig:
    app.state.bot_config = clean_config(config)
    return app.state.bot_config


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    user_message = request.message.strip()
    if not user_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    config = clean_config(request.config)
    app.state.bot_config = config
    if not config.knowledge_base.strip():
        return ChatResponse(reply=EMPTY_KB_REPLY)

    messages = [{"role": "system", "content": build_system_prompt(config)}]
    messages.extend(
        {"role": item.role, "content": item.content.strip()}
        for item in request.history
        if item.content.strip()
    )
    messages.append({"role": "user", "content": user_message})

    try:
        completion = get_openai_client().chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0,
        )
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc

    reply = completion.choices[0].message.content or FALLBACK_REPLY
    return ChatResponse(reply=reply.strip())
