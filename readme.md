# MailCraft AI

A Streamlit app that drafts B2B cold emails from a job posting and your company's project portfolio.

## Features
- Add a job by URL or by pasting the description
- Upload a project portfolio as a CSV
- Retrieves up to 3 related projects using ChromaDB
- Scores each draft with an LLM on five criteria and rewrites drafts that fail (up to 3 attempts)
- Shows matched and missing skills
- Edit, copy and download the email

## How it works
Read job → Extract details → Retrieve projects → Write email → Evaluate → Rewrite if needed

## Tech stack
Python, Streamlit, LangGraph, LangChain, Groq, ChromaDB, pandas

## Setup
1. Install the packages:

       pip install -r requirements.txt

2. Create `app/.env` with your Groq key:

       GROQ_API_KEY=your_key_here

3. Run from the project folder:

       streamlit run app/main.py

## CSV format

    Project Name,Skills,Description
    Task API,"Python, FastAPI, MySQL",REST API to create and update tasks

## Limitations
- Some job sites block URL reading, so paste the description instead.
- The AI can still make wrong claims. Check every email before sending.
- There is no login, so it is meant for local use.