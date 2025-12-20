#  ToxiCheck — Food Ingredient Toxicity Checker

An intuitive  that detects potentially **harmful or toxic ingredients** in food products using **image processing** and **data analysis**.

---

##  Tech Stack

**Frontend**

* HTML
* CSS
* JavaScript

**Backend**

* Python
* Flask

**Languages Used**

* HTML ~90%
* Python ~10%

---

##  Project Structure

```text
toxicheck/
│── backend/               # Flask backend APIs
│── frontend/              # HTML, CSS, JavaScript UI files
│── datas/                 # Ingredient datasets
│── images test/           # Test images for OCR
│── tested samples/        # Sample test cases
│── requirements.txt       # Python dependencies
```

---

## ⚙️ Prerequisites

-Python - 3.12 

## 🛠️ Installation & Setup

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/Bhuvaneswarishe/toxicheck.git
cd toxicheck
```

### 2️⃣ Create & Activate Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate     # Linux / macOS
venv\\Scripts\\activate        # Windows
```

### 3️⃣ Install Backend Dependencies

```bash
pip install -r requirements.txt
```

---

## 🚀 Running the Backend Server

Ensure your virtual environment is activated, then:

```bash
cd backend
python app.py
```

You should see:

```text
 * Running on http://127.0.0.1:5000
```

⚠️ **Keep this server running** — it powers the frontend API requests.

---

## 🌐 Running the Frontend

1. Navigate to the `frontend/` folder
2. Open `index.html` in any modern browser (Chrome / Edge / Firefox)

The frontend will:

* Upload food label images
* Display extracted ingredients
* Show toxicity analysis results

---

## 📸 Example Usage

1. Upload an image containing food ingredient labels
2. Backend performs OCR on the image
3. Ingredients are matched against toxicity data
4. Results are displayed in the browser UI

---

## 🧠 How It Works (Overview)

1. User uploads an image through the HTML interface
2. JavaScript sends the image to the Flask API
3. Python processes the image using OCR
4. Extracted ingredients are compared with stored datasets
5. Toxic or unsafe ingredients are identified
6. Results are returned to the frontend

---

## 🧪 Test Samples

You can try the application using example images from:

* `images test/`
* `tested samples/`


