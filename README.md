# TCG Deck Builder

A web-based trading card game deck builder built with Flask and Python. The project currently supports **Cardfight!! Vanguard Standard (D Regulation)**, allowing users to search cards, build decks, validate deck lists, and generate decks using AI.

## Features

- **Card Database:** Search and browse Cardfight!! Vanguard cards.
- **Deck Builder:** Create and manage decks by nation.
- **Deck Validation:** Check decks against Vanguard Standard format rules.
- **AI Deck Generation:** Generate a deck based on a user-provided strategy.
- **Card Information:** View card details and available card data.

## Installation

### Requirements
- Python 3.10 or newer
- Git
- An OpenAI API key (for AI deck generation)

### 1. Clone the repository

```bash
git clone https://github.com/kvh0004/tcg-deck-builder.git
cd tcg-deck-builder
```

### 2. Install dependencies

**Option A: Install directly (simplest)**

```bash
pip install -r requirements.txt
```

**Option B: Use a virtual environment (recommended)**

Windows:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Configure the OpenAI API key

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_api_key_here
```

An API key with available credits is required for AI deck generation.

### 4. Run the application

If you installed dependencies directly:

```bash
python app.py
```

If you used a virtual environment:

```powershell
.\.venv\Scripts\python.exe app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```
## Usage

1. Search for cards using the card search feature.
2. Create a deck and select its nation.
3. Add cards to the Main Deck and Ride Deck.
4. Validate the deck to check format requirements.
5. Enter a strategy in the AI Deck Generation section to generate a deck automatically.

**Note:** AI deck generation replaces the existing cards in the selected deck.

## Technologies Used

- Python
- Flask
- Flask-SQLAlchemy
- SQLite
- HTML, CSS, and JavaScript
- OpenAI API
- Bushiroad Cardfight!! Vanguard card data

## Project Purpose

This project was developed for CS 430 as an AI-powered web application. It is intended as an educational deck-building tool for Cardfight!! Vanguard.

## Team Member Contributions

Tanner De Weerdt-
I primarily contributed to the API integration and generated deck development based on the API suggestions. From the original app.py that laid out the basis for deck creation, database, and Flask application connection, I modified app.py to produce generated decks based on suggestions from the API and python scripting. Python handled the more complicated rules, ensuring the deck was valid for play, and it also combined the suggestion from the API to create the main deck for a user's inputs.

Kenny Hoang-
I primarily developed the Flask application, frontend, and card database functionality. I implemented the SQLite database using Flask-SQLAlchemy and integrated the official Bushiroad Cardfight!! Vanguard card data, including importing approximately 13,314 D-regulation cards and 258 expansions. I also developed the card search functionality, allowing users to search and browse cards using card names and card numbers. Additionally, I implemented the deck-building functionality, including deck creation, card quantities, Main Deck and Ride Deck management, and saving decks to the database. I worked on the Vanguard-specific deck validation and nation restrictions to ensure decks follow Standard format rules and only contain cards compatible with the selected nation. I also developed frontend features for managing decks and testing the application's functionality.
