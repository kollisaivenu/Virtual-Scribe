# Virtual-Scribe

A voice-powered exam platform for blind students. Upload a question paper, share the exam ID, and students interact with an AI scribe that reads questions aloud, takes dictated answers, and navigates the exam — all through voice.

## Architecture

- **Backend**: Python + FastAPI
- **Frontend**: React + Vite
- **Database**: PostgreSQL
- **File Storage**: S3 / MinIO
- **AI**: Claude API (question parsing + scribe)
- **Voice**: Web Speech API (browser-native STT/TTS)

## Quick Start

### 1. Start infrastructure

```bash
docker compose up -d
```

This starts PostgreSQL and MinIO.

### 2. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

uvicorn main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Usage

### Upload Flow
1. Click "Upload exam paper"
2. Enter exam title and duration
3. Upload a PDF — Claude parses it into structured questions
4. Copy the exam ID and share it with students

### Student Flow
1. Click "Take an exam"
2. Enter your name and the exam ID
3. The scribe greets you and reads question 1
4. Click the microphone and speak:
   - "Read me question 3"
   - "Can you rephrase that?"
   - "My answer is..."
   - "Next question"
   - "Repeat that"
5. Submit when done

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/exams | Create exam |
| GET | /api/exams/:id | Get exam |
| POST | /api/exams/:id/upload-paper | Upload & parse PDF |
| GET | /api/exams/:id/questions | Get questions |
| POST | /api/sessions/start | Start exam session |
| POST | /api/sessions/:id/submit | Submit exam |
| GET | /api/sessions/:id/results | View answers |
| POST | /api/scribe | Talk to scribe |
