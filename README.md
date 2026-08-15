# Realtime Voice AI Agent - RAG

**Author**: Sneha Jagtap Patil  
**Repository**: [Realtime-Voice-AI-Agent-RAG](https://github.com/sneha-jagtap-patil/Realtime-Voice-AI-Agent-RAG)

An intelligent voice-based AI agent that leverages **Retrieval-Augmented Generation (RAG)** to provide real-time assistance. Perfect for customer support, equipment troubleshooting, and knowledge-base queries.

---

## 🚀 Features

✅ **Real-time Voice Interaction** - Speak naturally with the AI agent  
✅ **RAG Integration** - Searches MongoDB vector database for relevant information  
✅ **Equipment Management** - Upload and manage equipment documentation  
✅ **Multi-turn Conversations** - Maintains context across interactions  
✅ **Semantic Search** - Uses Google Generative AI embeddings for vector search  
✅ **Text-to-Speech** - ElevenLabs TTS for natural responses  
✅ **Speech-to-Text** - Deepgram for accurate transcription  

---

## 🛠 Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.12)
- **Database**: MongoDB Atlas (Vector DB)
- **AI Pipeline**: Pipecat (Real-time AI framework)
- **LLM**: Groq (llama-3.1-8b-instant)
- **Embeddings**: Google Generative AI (gemini-embedding-001)
- **Speech-to-Text**: Deepgram
- **Text-to-Speech**: ElevenLabs
- **Async**: Motor (async MongoDB driver)

### Frontend
- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **UI Components**: Lucide Icons
- **State Management**: React Hooks
- **Real-time Client**: Pipecat JS Client

---

## 📋 Setup & Installation

### Prerequisites
- Python 3.12+
- Node.js 16+
- MongoDB Atlas Account
- API Keys for: Google Generative AI, Deepgram, Groq, ElevenLabs

### Backend Setup

1. Navigate to backend folder:
```bash
cd backend
```

2. Create and activate virtual environment:
```bash
# Windows
python -m venv rag_voice_env
.\rag_voice_env\Scripts\activate

# Mac/Linux
python3 -m venv rag_voice_env
source rag_voice_env/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file with API keys:
```env
MONGO_URL=mongodb+srv://user:password@cluster.mongodb.net/live_db
DB_NAME=live_db
LIVE_DB=true

GOOGLE_API_KEY=your_google_api_key
EMBEDDING_MODEL=models/gemini-embedding-001

DEEPGRAM_API_KEY=your_deepgram_key
GROQ_API_KEY=your_groq_key
GROQ_MODEL=llama-3.1-8b-instant
GROQ_BASE_URL=https://api.groq.com/openai/v1

ELEVENLABS_API_KEY=your_elevenlabs_key
ELEVENLABS_VOICE_ID=pNInz6obpgDQGcFmaJgB
```

5. Run backend:
```bash
python main.py
```

Backend runs on: **http://localhost:8002**

### Frontend Setup

1. Navigate to frontend folder:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Run development server:
```bash
npm run dev
```

Frontend runs on: **http://localhost:5173**

---

## 🐛 Recent Bug Fixes (2026-08-15)

### ✅ Bug #1: Invalid Logger Method
**Issue**: `logger.success()` doesn't exist in loguru library

**Affected Files**:
- `backend/app/services/rag.py` (line 140)
- `backend/app/routers/equipment.py` (line 275)

**Solution**: Replaced with `logger.info()`

---

### ✅ Bug #2 & #3: Text Duplication in Chat Streaming

**Issue**: Bot responses showed heavily duplicated text:
```
"HelloHello,, II''mm an an AI AI assistant assistant..."
"ItItItItlookslookslookslike..."
```

**Root Cause**: Multiple event subscriptions firing simultaneously for same message:
- `BotLlmText` (React hook)
- `BotTranscript` (React hook)
- `BotOutput` (React hook)
- `BotTtsText` (React hook)
- `client.on("botLlmText")` (Fallback - **DUPLICATE**)
- `client.on("bot-llm-text")` (Fallback - **DUPLICATE**)

Each event fired for the same text token, causing **6x duplication**!

**Affected File**: `frontend/src/hooks/pipecat-chat-events.ts`

**Solution**:
1. ✅ Kept ONLY `BotLlmText` subscription (canonical token stream)
2. ✅ Removed `BotTranscript`, `BotOutput`, `BotTtsText` handlers
3. ✅ Removed entire fallback `useEffect` with `client.on()` subscriptions
4. ✅ Using ONLY React context hooks (`useRTVIClientEvent`)

**Result**: Each text token appends exactly once ✓

---

## 📡 API Endpoints

### Equipment Management
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/equipment` | Create new equipment |
| GET | `/api/v1/equipment` | List all equipment |
| GET | `/api/v1/equipment/{id}` | Get equipment details |
| POST | `/api/v1/equipment/{id}/documents` | Upload documentation |

### Real-time Streaming
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/stream/connect` | Get WebSocket URL |
| WS | `/api/v1/stream/ws/{equipment_id}` | WebSocket for voice chat |

### Health Check
| Method | Endpoint | Response |
|--------|----------|----------|
| GET | `/health` | `{"status": "healthy"}` |

---

## 💬 Usage Guide

1. **Start Services**:
   - Backend: `python main.py` (port 8002)
   - Frontend: `npm run dev` (port 5173)

2. **Select Equipment**: Choose from dropdown

3. **Upload Documentation** (Optional):
   - Click "Upload Doc"
   - Select PDF or text file
   - System extracts and embeds content

4. **Start Conversation**:
   - Click "Start" button
   - Speak or type your question
   - Agent searches knowledge base and responds

5. **View Sources**:
   - Responses show relevant document chunks
   - Click on chunk to see full context

---

## 📁 Project Structure

```
RAG_Voice_AI_Agent/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   │   ├── document.py          # Document data models
│   │   │   ├── equipment.py         # Equipment data models
│   │   │   └── rag.py               # RAG response models
│   │   ├── routers/
│   │   │   ├── equipment.py         # Equipment endpoints
│   │   │   └── stream.py            # WebSocket endpoints
│   │   ├── services/
│   │   │   ├── bot.py               # Pipecat bot logic
│   │   │   ├── config.py            # Settings & configuration
│   │   │   ├── database.py          # MongoDB connection
│   │   │   ├── embeddings.py        # Embedding service
│   │   │   ├── rag.py               # RAG retrieval logic
│   │   │   └── text_extraction.py   # Document parsing
│   │   └── __init__.py
│   ├── main.py                      # FastAPI application
│   ├── requirements.txt             # Python dependencies
│   └── .env                         # Environment variables
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── BotJsonCard.tsx
│   │   │   ├── BotMessageBubble.tsx
│   │   │   ├── RealTimeChatPanel.tsx
│   │   │   └── UserMessageBubble.tsx
│   │   ├── hooks/
│   │   │   └── pipecat-chat-events.ts
│   │   ├── pages/
│   │   │   └── Stream.tsx
│   │   ├── types/
│   │   │   ├── BotJson.ts
│   │   │   ├── ChatMessage.ts
│   │   │   └── Chunk.ts
│   │   ├── utils/
│   │   │   ├── api.ts
│   │   │   └── chat.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── package.json
│
└── README.md
```

---

## 🔧 Environment Variables

| Variable | Purpose | Example |
|----------|---------|---------|
| MONGO_URL | MongoDB connection | `mongodb+srv://...` |
| GOOGLE_API_KEY | Embeddings API | `AIza...` |
| DEEPGRAM_API_KEY | Speech-to-Text | `005450...` |
| GROQ_API_KEY | LLM API | `gsk_...` |
| ELEVENLABS_API_KEY | Text-to-Speech | `sk_...` |
| GROQ_MODEL | LLM Model | `llama-3.1-8b-instant` |
| EMBEDDING_MODEL | Embedding Model | `models/gemini-embedding-001` |

---

## ❓ Troubleshooting

### Backend Issues

**Problem**: `ModuleNotFoundError: No module named 'fastapi'`
```bash
# Solution: Install dependencies
pip install -r requirements.txt
```

**Problem**: MongoDB connection timeout
```
# Solution: Check MONGO_URL in .env and ensure IP whitelist in Atlas
```

**Problem**: API key errors
```
# Solution: Verify all API keys in .env are valid and have required permissions
```

### Frontend Issues

**Problem**: WebSocket connection fails
```
# Solution: Ensure backend is running on port 8002
# Check browser console for detailed error
```

**Problem**: Text still appears duplicated
```
# Solution: Clear browser cache (Ctrl+Shift+Del)
# Refresh page (F5)
```

---

## 📊 Database Schema

### Collections in MongoDB

**equipment**
```json
{
  "_id": ObjectId,
  "name": String,
  "tenant_id": String,
  "created_at": Date,
  "updated_at": Date
}
```

**documents_metadata**
```json
{
  "_id": ObjectId,
  "equipment_id": ObjectId,
  "tenant_id": String,
  "file_name": String,
  "embedding_status": "processing|completed|failed",
  "created_at": Date
}
```

**document_chunks**
```json
{
  "_id": ObjectId,
  "document_id": ObjectId,
  "equipment_id": ObjectId,
  "text": String,
  "embedding": [float],
  "chunk_id": String,
  "chunk_index": Number,
  "file_name": String,
  "tenant_id": String,
  "is_disabled": Boolean
}
```

---

## 🚀 Deployment

### Production Checklist
- [ ] Set `LIVE_DB=true` in backend .env
- [ ] Update MongoDB connection string for production
- [ ] Generate secure API keys for all services
- [ ] Configure CORS origins for production domain
- [ ] Enable SSL/TLS for WebSocket (wss://)
- [ ] Set up environment-specific .env files
- [ ] Test all API endpoints before deployment
- [ ] Configure error logging and monitoring

---

## 📝 Contributing

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 👋 Author

**Sneha Jagtap Patil**

- GitHub: [@sneha-jagtap-patil](https://github.com/sneha-jagtap-patil)
- Repository: [Realtime-Voice-AI-Agent-RAG](https://github.com/sneha-jagtap-patil/Realtime-Voice-AI-Agent-RAG)

---

## 📞 Support

For issues, questions, or suggestions:
1. Check existing GitHub issues
2. Create a new issue with detailed description
3. Include error logs and steps to reproduce

---

**Last Updated**: August 15, 2026  
**Status**: ✅ Production Ready  
**Version**: 1.0.0
