# Universal Support Chatbot

A compact FastAPI support chatbot with two modes in one page:

- Owner Mode: paste product docs, company name, bot name, and a welcome message.
- Customer Mode: chat with a GPT-powered assistant that answers strictly from the owner-provided knowledge base.

Everything is stored in memory. There is no external database.

## Setup

```bash
pip install -r requirements.txt
```

Update `.env` with your OpenAI API key:

```bash
OPENAI_API_KEY=your_key_here
```

## Run

```bash
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

## How It Works

The backend starts with the sample `knowledge.txt` content in memory. In the browser, the owner can replace it with any product docs, FAQ, terms, pricing, or policy text and click **Save & Apply**. That updates the in-memory config and resets the chat.

The knowledge base is swap-able: just paste new docs into the Owner Panel. If you want a different startup default, replace `knowledge.txt` with your own docs and restart the server.

The backend injects the active knowledge base into the system prompt and instructs the model to answer only from that documentation. If the answer is not present, the bot replies:

```text
I don't have information on that, please contact support directly
```

## API

`GET /config`

Returns the active in-memory bot configuration.

`POST /config`

```json
{
  "knowledge_base": "Your docs here",
  "company_name": "FlowDesk",
  "bot_name": "FlowDesk Support Assistant",
  "welcome_message": "Hi! How can I help you today?"
}
```

`POST /chat`

```json
{
  "message": "How do I reset my password?",
  "history": [
    { "role": "user", "content": "Hi" },
    { "role": "assistant", "content": "Hi! How can I help?" }
  ]
}
```

Response:

```json
{
  "reply": "To reset your password, go to the sign-in page and select Forgot password. Password reset links are valid for 30 minutes."
}
```
