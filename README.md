# CivicLens AI — BuildSetu MVP

A small, runnable prototype for community issue reporting and moderator review.

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Run:
   ```bash
   python -m venv .venv
   ```
4. Activate the environment:
   - Windows PowerShell: `.venv\Scripts\Activate.ps1`
   - macOS/Linux: `source .venv/bin/activate`
5. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
6. Start the app:
   ```bash
   streamlit run app.py
   ```

## Included
- Report submission with optional photo
- Transparent category and priority suggestions
- Possible duplicate flag based on text similarity
- Moderator status updates
- CSV export and SQLite persistence

## Honest scope
The current MVP uses keyword rules and text similarity, not trained image-recognition or speech-recognition models. The uploaded photo is stored and shown to the moderator; it is not automatically classified. Voice, multilingual support, trained vision models, semantic matching, login and production hosting are planned integrations.

This is a demonstration prototype, not an official municipal complaint service.

## Live Demo

https://civiclens-ai-njpd5pmnyuwsycebavp9tp.streamlit.app/

## Screenshots

### 1. Report Submission

    ![Report Submission](Report_Submission.png)

### 2. Duplicate Detection
### 3. Moderator Dashboard
     ![Moderator Dashboard](Moderator_Dashboard.png)
