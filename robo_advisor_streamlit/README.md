# Robo Advisor - Streamlit Frontend

A modern, interactive web interface for the Robo Advisor application built with Streamlit.

## Features

- 📊 Interactive dashboard with portfolio overview
- 📈 Real-time market data visualization
- 💹 Trading interface
- 🔒 Secure authentication
- 📱 Responsive design

## Prerequisites

- Python 3.8+
- pip (Python package manager)

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd robo-advisor/robo_advisor_streamlit
   ```

2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` file in the project root and add your configuration:
   ```
   API_BASE_URL=http://localhost:8000
   ```

## Running the Application

1. Start the FastAPI backend server:
   ```bash
   cd ../backend
   uvicorn main:app --reload
   ```

2. In a new terminal, start the Streamlit frontend:
   ```bash
   cd ../robo_advisor_streamlit
   streamlit run app.py
   ```

3. Open your browser and navigate to `http://localhost:8501`

## Project Structure

```
robo_advisor_streamlit/
├── app.py                 # Main Streamlit application
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── .env                   # Environment variables (not in version control)
```

## Testing

Run the test suite with:

```bash
pytest --cov=.
```

## Development

To contribute to this project:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.
