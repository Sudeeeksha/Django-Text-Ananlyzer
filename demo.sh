#!/bin/bash

# Text Analyzer API Demo Script
# This script demonstrates all functionality of the text analysis backend

echo "=============================================="
echo "      Text Analyzer Backend Demo"
echo "=============================================="

BASE_URL="http://localhost:8000"
TIMESTAMP=$(date +%s)
USERNAME="demo$TIMESTAMP"
EMAIL="demo$TIMESTAMP@example.com"
PASSWORD="securepass123"

echo ""
echo "Demo Overview:"
echo "1. Register new user"
echo "2. Login and get auth token"
echo "3. Submit text paragraphs"
echo "4. Monitor background processing"
echo "5. Search for words"
echo "6. View user statistics"
echo ""

# Function to make API calls and display results
api_call() {
    local method=$1
    local endpoint=$2
    local data=$3
    local headers=$4
    
    echo "$method $endpoint"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    
    if [ -n "$data" ]; then
        if [ -n "$headers" ]; then
            response=$(curl -s -X "$method" "$BASE_URL$endpoint" -H "Content-Type: application/json" -H "$headers" -d "$data")
        else
            response=$(curl -s -X "$method" "$BASE_URL$endpoint" -H "Content-Type: application/json" -d "$data")
        fi
    else
        if [ -n "$headers" ]; then
            response=$(curl -s -X "$method" "$BASE_URL$endpoint" -H "$headers")
        else
            response=$(curl -s -X "$method" "$BASE_URL$endpoint")
        fi
    fi
    
    echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"
    echo ""
    
    # Extract token if this is a login response
    if [[ "$endpoint" == *"/login/"* ]] && [[ "$response" == *"token"* ]]; then
        AUTH_TOKEN=$(echo "$response" | grep -o '"token":"[^"]*"' | cut -d'"' -f4)
        echo "Auth token saved: $AUTH_TOKEN"
        echo ""
    fi
}

echo "Step 1: Testing API Root"
api_call "GET" "/api/"

echo "Step 2: Registering new user ($USERNAME)"
register_data="{
  \"username\": \"$USERNAME\",
  \"email\": \"$EMAIL\",
  \"password\": \"$PASSWORD\",
  \"password_confirm\": \"$PASSWORD\",
  \"first_name\": \"Demo\",
  \"last_name\": \"User\"
}"
api_call "POST" "/api/users/auth/register/" "$register_data"

echo "Step 3: Logging in user"
login_data="{
  \"username\": \"$USERNAME\",
  \"password\": \"$PASSWORD\"
}"
api_call "POST" "/api/users/auth/login/" "$login_data"

if [ -z "$AUTH_TOKEN" ]; then
    echo "Failed to get auth token. Exiting."
    exit 1
fi

echo "Step 4: Submitting text paragraphs"
paragraphs_data='{
  "title": "Demo Text Analysis",
  "paragraphs": [
    "The quick brown fox jumps over the lazy dog. This sentence contains every letter of the alphabet and demonstrates word frequency analysis effectively.",
    "Python programming language is powerful for text analysis and data science. Python developers use various libraries for natural language processing and text mining projects.",
    "Machine learning algorithms can process large amounts of text data efficiently. Text analysis helps extract meaningful insights from unstructured data sources in modern applications."
  ]
}'
api_call "POST" "/api/paragraphs/submit/" "$paragraphs_data" "Authorization: Token $AUTH_TOKEN"

echo "Step 5: Waiting for background processing (5 seconds)..."
sleep 5

echo "Step 6: Checking processing status"
api_call "GET" "/api/paragraphs/submissions/1/status/" "" "Authorization: Token $AUTH_TOKEN"

echo "Step 7: Searching for word 'text'"
search_data='{"word": "text"}'
api_call "POST" "/api/paragraphs/search/" "$search_data" "Authorization: Token $AUTH_TOKEN"

echo "Step 8: Listing user submissions"
api_call "GET" "/api/paragraphs/submissions/" "" "Authorization: Token $AUTH_TOKEN"

echo "Step 9: Viewing user word frequencies"
api_call "GET" "/api/paragraphs/words/" "" "Authorization: Token $AUTH_TOKEN"

echo "Step 10: Checking user profile"
api_call "GET" "/api/users/auth/profile/" "" "Authorization: Token $AUTH_TOKEN"

echo ""
echo "=============================================="
echo "  Demo Complete!"
echo "=============================================="
echo ""
echo " Key Features Demonstrated:"
echo "• User registration & authentication"
echo "• Text paragraph submission"
echo "• Background word frequency processing"
echo "• Word search with ranking"
echo "• User data isolation"
echo "• Historical analysis across submissions"
echo ""
echo " For manual testing:"
echo "• Auth Token: $AUTH_TOKEN"
echo "• Username: $USERNAME"
echo "• Use Postman collection or curl commands"
echo ""