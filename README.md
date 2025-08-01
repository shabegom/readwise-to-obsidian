# Readwise to Obsidian Integration

This project automatically processes documents from Readwise Reader and exports them to various destinations including Obsidian and Raindrop.io.

## Features

- Fetches archived documents from Readwise Reader
- Extracts content from articles, newsletters, and PDFs
- Processes documents with AI-powered highlight extraction
- Generates summaries and metadata enhancement
- Exports to Obsidian as markdown notes
- Exports to Raindrop.io as bookmarks
- Caches processed document IDs to avoid duplicates

## Prerequisites

- Python 3.8+
- Readwise account with Reader access
- API tokens for integrated services

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd readwise-to-obsidian
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your API tokens and settings
   ```

## Configuration

Copy `.env.example` to `.env` and fill in the required values:

- `RW_COOKIE`: Your Readwise cookie for accessing Reader API
- `READWISE_TOKEN`: Your Readwise API token
- `RAINDROP_TOKEN`: Your Raindrop.io API token
- `OPENROUTER_API_KEY`: API key for OpenRouter (for AI processing)
- `VOYAGEAI_API_KEY`: API key for Voyage AI (for embeddings)

## Usage

Run the application:
```bash
python src/main.py
```

The application will:
1. Fetch new archived documents from Readwise Reader
2. Process the content
3. Export to configured destinations
4. Continue running and checking for new documents every 12 seconds

## Project Structure

```
readwise_to_obsidian/
├── src/
│   ├── main.py                 # Application entry point
│   ├── config/                 # Configuration management
│   ├── core/                   # Core business logic
│   ├── api/                    # API clients
│   ├── content/                # Content processing
│   ├── ai/                     # AI processing components
│   └── export/                 # Export/Output handlers
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variable examples
└── README.md                  # Project documentation
```

## Development

### Adding New Features

1. Follow the existing project structure
2. Use type hints for all function parameters and return values
3. Add logging for important operations
4. Handle errors gracefully with try/except blocks
5. Write modular, single-responsibility components

### Testing

```bash
# Run the application
python src/main.py
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

This project is licensed under the MIT License.