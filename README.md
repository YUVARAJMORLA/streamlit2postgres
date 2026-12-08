# PostgreSQL + Streamlit AI SQL Assistant

A simple Streamlit application connected to PostgreSQL that supports CRUD operations and lets users query database records using natural language with Google's Gemini API.

## Features

- Perform CRUD operations on PostgreSQL records.
- View and manage users through an interactive interface.
- Ask questions about database records in natural language.
- Use Gemini to generate SQL queries from user questions.
- Execute queries and get human-readable answers.
- Dynamically discover database tables and columns.

## Tech Stack

- Python
- Streamlit
- PostgreSQL
- Psycopg2
- Google Gemini API

## Setup

**1. Clone the repository**

```bash
git clone https://github.com/YUVARAJMORLA/streamlit2postgres.git
cd streamlit2postgres
```

**2. Create and activate a virtual environment**

```bash
python -m venv venv
venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure environment variables**

Create a `.env` file using `.env.example` and add your PostgreSQL credentials and Gemini API key.

```env
PGHOST=localhost
PGPORT=5432
PGDATABASE=your_database
PGUSER=postgres
PGPASSWORD=your_password

GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-2.5-flash
```

**5. Run the application**

```bash
streamlit run app.py
```

## How It Works

1. Connects to PostgreSQL and retrieves database schema information.
2. Takes a natural-language question from the user.
3. Gemini converts the question into a PostgreSQL query.
4. The application executes the query and retrieves the results.
5. Gemini converts the results into a human-readable response.

## Example Questions

- How many users are in the database?
- Show all admin users.
- create user yuvaraj
- delete user yuvaraj
  
