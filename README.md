ToxiCheck — Food Ingredient Toxicity Checker

An intuitive full-stack web application to detect potentially harmful or toxic ingredients in food products using image processing and data analysis.

Frontend: HTML | CSS | JavaScript
Backend: Python | Flask
Languages Used: HTML ~90%, Python ~10% 
GitHub

🧩 Project Structure
toxicheck/
│── backend/               # Flask backend APIs
│── frontend/              # HTML, CSS, JS UI files
│── datas/                 # Dataset of ingredients
│── images test/           # Test images
│── tested samples/        # Sample test cases
│── requirements.txt       # Python dependencies

⚙️ Prerequisites

Before you run the app, make sure you have:

✔️ Python 3.8+ installed
✔️ Git installed

🛠️ Installation & Setup
1. Clone the repo
git clone https://github.com/Bhuvaneswarishe/toxicheck.git
cd toxicheck

2. Create and activate a Python virtual environment
python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate

3. Install backend dependencies
pip install -r requirements.txt

🚀 Running the Backend Server

Make sure your virtual environment is active, then run:

cd backend
python app.py


You should see something like:

 * Running on http://127.0.0.1:5000


Leave this running — this powers the API your frontend will call.

🌐 Viewing the Frontend

Open the frontend/ folder.

Open index.html in your browser (Chrome/Edge/Firefox).

The front end will connect to your Flask backend to:

Upload food label images

Display extracted ingredients

Show toxicity results

📸 Example Usage

Upload food image (label with ingredients).

Backend extracts text & checks against known ingredient data.

Results appear in browser UI.


🧠 How It Works (Short Summary)

User uploads an image via HTML page.

JavaScript sends it to the Flask API.

Python performs OCR and data lookup.

Identifies toxic or unsafe ingredients.

Sends results back to frontend for display.

🧪 Test Sample Images

Check the images test/ and tested samples/ folders for example image files to try out the app.
