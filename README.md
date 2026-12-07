# Victoria Health Search

Victoria is an HTML, CSS, and JavaScript chat interface with offline English
conversation replies for greetings, daily life, feelings, friendship, humor,
encouragement, and goodbyes. It also replies to greetings in Spanish, answers
common menstrual-health questions offline, and returns Google Search links for
other health questions filtered to selected domains, including Women's Health,
NHS, WHO, MedlinePlus, CDC, ACOG, FDA, and KidsHealth.

This project does not use generative AI or diagnose conditions. Period
guidance is general education and includes Google Search links for further
reading. Google receives a search query only when the user opens a results
link. Users should avoid putting names or other identifying details in
searches. Chat messages are automatically saved only in the current browser
on this device and can be removed with **Clear conversation**. For urgent
symptoms, contact local emergency services rather than relying on search.

The GitHub Pages site runs entirely in the browser and does not need a Flask
server. The optional Flask app serves the same static files locally and
provides a `/chat` API for backend tests.

## Run on Windows

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open <http://127.0.0.1:5000> while the Python app is running, or use the
deployed GitHub Pages site. No Google API key is needed to generate search links.

## Run tests

```powershell
.\.venv\Scripts\python.exe -m unittest .\test_app.py -v
node .\test_script.js
```

This Flask app needs a Python host; GitHub Pages alone cannot run the Python
backend.
