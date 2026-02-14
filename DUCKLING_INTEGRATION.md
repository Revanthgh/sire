# Duckling Integration Guide

## Overview
Duckling is a Haskell-based parser for extracting temporal and numeric entities:
- **Dates & Times**: "tomorrow at 3pm", "next Monday", "in 2 hours"
- **Durations**: "for 30 minutes", "2 days"
- **Numbers**: "five", "123", "half"
- **Phone Numbers**: "555-1234", "+1-800-555-0100"

## Architecture

```
User Input: "Schedule meeting with John tomorrow at 3pm"
     │
     ├─→ Duckling Server (localhost:8000)
     │   └─→ Extracts: time="2026-02-13T15:00:00"
     │
     └─→ OpenAI/SpaCy
         └─→ Extracts: user=["John"], intent="schedule_meeting"
```

## Setup Options

### Option 1: Docker (Recommended)

```bash
# Start Duckling server
docker run -d -p 8000:8000 --name duckling rasa/duckling

# Verify it's running
curl http://localhost:8000
```

### Option 2: Local Installation

```bash
# Install Stack (Haskell build tool)
curl -sSL https://get.haskellstack.org/ | sh

# Clone and build Duckling
git clone https://github.com/facebook/duckling.git
cd duckling
stack build

# Run server
stack exec duckling-example-exe
```

## Usage

### 1. As HTTP Server (Server Mode)

```python
from my_package.duckling_service.duckling_client import get_duckling_client

# Initialize client
duckling = get_duckling_client("http://localhost:8000")

# Extract entities
result = duckling.extract_entities(
    text="Call John tomorrow at 3pm for 30 minutes",
    dimensions=["time", "duration", "phone-number"]
)

print(result)
# {
#   "status": "success",
#   "extracted_values": {
#     "time": [{"value": "2026-02-13T15:00:00", "grain": "hour"}],
#     "duration": [{"value": 1800, "unit": "second"}]
#   }
# }
```

### 2. As Client Library (Client Mode)

For client mode, you would use the Duckling Haskell library directly, but this is **not recommended** for Python. Use server mode instead.

## Integration with SIRE

### Update main.py

```python
from my_package.duckling_service.duckling_client import get_duckling_client

# In your NLU pipeline
class SignalRSpeechClient:
    def __init__(self):
        # ...existing code...
        self.duckling = get_duckling_client()
    
    async def handle_final_result(self, text: str):
        # 1. Extract temporal/numeric entities with Duckling
        duckling_result = self.duckling.extract_entities(text)
        
        # 2. Extract named entities with OpenAI/SpaCy
        entity_result = self.entity_extractor.extract_entities(
            input_data,
            duckling_output=duckling_result
        )
        
        # 3. Merge results
        all_entities = {
            **entity_result.entities,
            "time": duckling_result['extracted_values'].get('time', []),
            "duration": duckling_result['extracted_values'].get('duration', []),
            "number": duckling_result['extracted_values'].get('number', [])
        }
```

## API Reference

### DucklingClient.extract_entities()

```python
result = duckling.extract_entities(
    text="tomorrow at 3pm",
    dimensions=["time", "duration", "number", "phone-number"],
    locale="en_US",
    reference_time="2026-02-12T10:00:00"
)
```

**Parameters:**
- `text`: Input text to parse
- `dimensions`: Entity types to extract (default: all)
- `locale`: Language/region (en_US, en_GB, etc.)
- `reference_time`: Reference timestamp for relative dates

**Returns:**
```python
{
    "status": "success",
    "data": [...],  # Raw Duckling output
    "extracted_values": {
        "time": [{"value": "2026-02-13T15:00:00", "grain": "hour", "text": "tomorrow at 3pm"}],
        "duration": [],
        "number": [],
        "phone_number": []
    },
    "processing_time_ms": 12.5
}
```

## Testing

```bash
# Test Duckling integration
cd PythonSpeechService
python test_duckling_integration.py

# Health check
curl http://localhost:8000/parse \
  -d 'text=tomorrow at 3pm' \
  -d 'locale=en_US'
```

## Deployment

### Docker Compose

Add to `docker-compose.yml`:

```yaml
services:
  duckling:
    image: rasa/duckling
    ports:
      - "8000:8000"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000"]
      interval: 30s
      timeout: 10s
      retries: 3
  
  python-service:
    depends_on:
      - duckling
    environment:
      - DUCKLING_URL=http://duckling:8000
```

### Azure Container Apps

Deploy Duckling as separate container app:
```bash
az containerapp create \
  --name duckling-service \
  --resource-group rsg-aicore-scr-eastus2-001 \
  --image rasa/duckling \
  --target-port 8000 \
  --ingress external
```

## Performance

- **Latency**: ~10-50ms per request
- **Accuracy**: 95%+ for English temporal expressions
- **Concurrency**: Handles 100+ requests/sec

## Troubleshooting

### Duckling server not responding
```bash
# Check if server is running
docker ps | grep duckling

# Check logs
docker logs duckling

# Restart
docker restart duckling
```

### Connection refused
- Verify server is running on port 8000
- Check firewall settings
- Update `DUCKLING_URL` in environment variables

## References

- Duckling GitHub: https://github.com/facebook/duckling
- Rasa Duckling Docker: https://hub.docker.com/r/rasa/duckling
- Duckling API Docs: https://duckling.wit.ai/
