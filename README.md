# Text Analyzer Backend

A Django-based backend system for text analysis with word frequency computation and search functionality. Users can submit paragraphs, and the system processes them in the background using Celery to build word frequency indexes for fast searching.

## Start

### Prerequisites
- Docker and Docker Compose installed
- Git

### Setup (Single Command)
```bash
git clone <https://github.com/Sudeeeksha/Django-Text-Ananlyzer>
cd text-analyzer-backend
docker-compose up --build
```

The system will start with:
- **Django API**: http://localhost:8000
- **PostgreSQL Database**: Running in container
- **Redis Message Broker**: Running in container  
- **Celery Worker**: Processing background tasks

## Features

- **User Management**: Registration, login, profile management
- **Text Submission**: Submit multiple paragraphs in one request
- **Background Processing**: Async word frequency computation using Celery
- **Word Search**: Find top 10 paragraphs where a word appears most frequently
- **User Isolation**: Each user only sees their own data
- **Historical Analysis**: Search across all user's previous submissions
- **Containerized**: Runs with single Docker command

## Testing

### Option 1: Automated Demo Script 
```bash
chmod +x demo.sh
./demo.sh
```

This script will:
1. Register a new user
2. Submit sample paragraphs
3. Wait for background processing
4. Search for words
5. Display all results

### Option 2: Manual Testing with Postman
1. Import `postman_collection.json` into Postman
2. Set `baseUrl` variable to `http://localhost:8000`
3. Run requests in order: Register → Login → Submit → Search

### Option 3: Manual cURL Commands

#### Register User
```bash
curl -X POST http://localhost:8000/api/users/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "securepass123", 
    "password_confirm": "securepass123"
  }'
```

#### Login (save the token)
```bash
curl -X POST http://localhost:8000/api/users/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "securepass123"
  }'
```

#### Submit Paragraphs (replace YOUR_TOKEN)
```bash
curl -X POST http://localhost:8000/api/paragraphs/submit/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token YOUR_TOKEN" \
  -d '{
    "title": "Sample Analysis",
    "paragraphs": [
      "The quick brown fox jumps over the lazy dog.",
      "Python programming is great for text analysis.",
      "Machine learning processes large amounts of text data."
    ]
  }'
```

#### Search for Word (after processing completes)
```bash
curl -X POST http://localhost:8000/api/paragraphs/search/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token YOUR_TOKEN" \
  -d '{"word": "text"}'
```

## API Endpoints

### Authentication
- `POST /api/users/auth/register/` - Register new user
- `POST /api/users/auth/login/` - Login user
- `POST /api/users/auth/logout/` - Logout user  
- `GET /api/users/auth/profile/` - Get user profile

### Paragraphs
- `POST /api/paragraphs/submit/` - Submit paragraphs for analysis
- `GET /api/paragraphs/submissions/` - List user's submissions
- `GET /api/paragraphs/submissions/{id}/` - Get submission details
- `GET /api/paragraphs/submissions/{id}/status/` - Check processing status
- `DELETE /api/paragraphs/submissions/{id}/delete/` - Delete submission

### Word Analysis  
- `POST /api/paragraphs/search/` - Search for word in user's paragraphs
- `GET /api/paragraphs/words/` - List all analyzed words with frequencies

## Architecture

### Tech Stack
- **Backend**: Django + Django REST Framework
- **Database**: PostgreSQL
- **Message Broker**: Redis
- **Background Tasks**: Celery
- **Containerization**: Docker + Docker Compose

### Data Models
- **User**: Extended Django user with text analysis statistics
- **ParagraphSubmission**: Groups multiple paragraphs with processing status
- **Paragraph**: Individual text content with word count
- **WordFrequency**: Pre-computed word frequencies for fast searching

### Background Processing Flow
1. User submits paragraphs via API
2. Celery task processes text in background
3. Words are extracted and normalized
4. Word frequencies are calculated and stored
5. User can search for words instantly

## Key Implementation Details

### Word Processing Algorithm
- Extracts words using regex (letters, numbers, hyphens, underscores)
- Normalizes to lowercase
- Filters words with minimum 2 characters
- Counts frequencies per paragraph and aggregates per user

### Search Algorithm
- Maintains WordFrequency index per user per word
- Stores paragraph-level frequency mapping in JSON field
- Returns top 10 paragraphs ranked by word frequency
- Calculates frequency percentages for relevance

### User Isolation
- All queries filtered by authenticated user
- Token-based authentication for API security
- Each user only sees their own submissions and results

## Development

### Project Structure
```
textanalyzer/           # Django project settings
users/                  # User management app
paragraphs/            # Text analysis app
requirements.txt       # Python dependencies
docker-compose.yml     # Multi-container setup
Dockerfile            # Django app container
```

### Local Development
```bash
# Run database migrations
docker-compose exec web python manage.py migrate

# Create admin user
docker-compose exec web python manage.py createsuperuser

# View logs
docker-compose logs -f celery    # Background task logs
docker-compose logs -f web       # Django logs
```

### Stopping the System
```bash
docker-compose down        # Stop containers
docker-compose down -v     # Stop and remove data volumes
```

## Expected Demo Results

When running the demo script, you should see:
- User registration with auth token
- Paragraph submission accepted
- Celery worker processing in background (check logs)
- Word search returning ranked paragraphs by frequency
- User statistics updated with submission count

## Notes

- **Processing Time**: Small texts process in milliseconds, large texts may take seconds
- **Word Extraction**: Uses regex to handle hyphenated words, contractions, etc.
- **Scalability**: Celery enables horizontal scaling of text processing
- **Data Persistence**: All data stored in PostgreSQL with proper relationships

## Troubleshooting

**Containers won't start**: Ensure Docker is running and ports 8000, 5432, 6379 are free
**Processing doesn't complete**: Check Celery worker logs: `docker-compose logs celery`
**Token errors**: Make sure to use `Authorization: Token your-token-here` header format
**Search returns empty**: Wait for background processing to complete (check status endpoint)

---

**System Requirements Met:**
- ✅ User registration and session management
- ✅ Multiple paragraph submission
- ✅ Word frequency analysis across user's text
- ✅ Top 10 paragraph search by word frequency
- ✅ Single command deployment with Docker
- ✅ Clean code structure and documentation