# Install

    py -3.11 -m venv venv
    source venv/Scripts/activate
    python -m pip install --upgrade pip
    pip install -r requirements.txt


# Run Marimo server

    # Create new file
    marimo new

    # Run notebook 
    marimo run mail_analysis.py
    
    # Edit notebook
    marimo edit mail_analysis.py

    # Edit notebook with explicit path to .mbox file
    marimo edit mail_analysis.py -- "C:\temp\my_mailbox.mbox"


# Authentication

Using custom App Password created under "2-step Verification" in Google account.
