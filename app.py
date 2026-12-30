import pytesseract
import shutil
from io import BytesIO
from PIL import Image
from flask import Flask, render_template, request, jsonify
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import socket
import ipaddress
import pymupdf as fitz
from werkzeug.utils import secure_filename
pytesseract.pytesseract.tesseract_cmd = (
    shutil.which("tesseract")
    or r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

app = Flask(__name__)
# Security: Limit total request size to 6 MB
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024
@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({
        "error": "Uploaded file is too large. Maximum request size is 6 MB."
    }), 413


def simplify_form_text(text):

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    important_info = []
    required_documents = []

    important_keywords = [
    "application start date:",
    "last date to apply:",
    "last date:",
    "deadline:",
    "written examination date:",
    "exam date:"
    ]

    document_keywords = [
        "certificate", "mark sheet", "photo",
        "signature", "identity proof", "aadhaar",
        "community certificate", "income certificate"
    ]

    for line in lines:
        lower_line = line.lower()

        # Important information
        if any(word in lower_line for word in important_keywords):
            important_info.append(line)

        elif "age" in lower_line and any(char.isdigit() for char in line):
            important_info.append(line)

        elif (
            "passed" in lower_line
            or "educational qualification" in lower_line
            or "computer knowledge" in lower_line
        ):
            important_info.append(line)

        elif (
            "application fee" in lower_line
            and ("rs." in lower_line or "₹" in line)
        ):
            important_info.append(line)

        # Required documents
        if any(word in lower_line for word in document_keywords):
            required_documents.append(line)

    important_info = list(dict.fromkeys(important_info))
    required_documents = list(dict.fromkeys(required_documents))

    explanations = {
        "eligibility": "Requirements a person must satisfy to apply.",
        "qualification": "The education or degree required.",
        "application fee": "The amount you need to pay to apply.",
        "last date": "The final date to submit your application.",
        "age limit": "The minimum and maximum age allowed.",
        "date of birth": "The date on which a person was born.",
        "identity proof": "A document used to verify your identity.",
        "community certificate": "A document showing your community category.",
        "income certificate": "A document showing your family's income.",
        "signature": "Your official handwritten or digital sign.",
        "supporting documents": "Extra documents required with your application."
    }

    simple_explanations = []
    full_text = text.lower()

    for term, explanation in explanations.items():
        if term in full_text:
            simple_explanations.append({
                "term": term.title(),
                "explanation": explanation
            })

    checklist = [
        "Read all application instructions.",
        "Check eligibility and qualification requirements.",
        "Verify the application deadline.",
        "Check the application fee, if applicable.",
        "Prepare the required documents.",
        "Review all details before submitting."
    ]

    return {
        "important_information": important_info,
        "required_documents": required_documents,
        "simple_explanations": simple_explanations,
        "checklist": checklist
    }



@app.route("/")
def home():
    return render_template("index.html")

@app.route("/process-link", methods=["POST"])
def process_link():

    data = request.get_json()
    url = data.get("url", "").strip() if data else ""

    try:
        parsed = urlparse(url)

        if parsed.scheme not in ["http", "https"] or not parsed.hostname:
            return jsonify({
                "error": "Please enter a valid HTTP or HTTPS URL."
            }), 400

        if parsed.username or parsed.password:
            return jsonify({
                "error": "URL credentials are not allowed."
            }), 400

        # Security: Validate hostname
        hostname = parsed.hostname.strip().lower()

        if not hostname:
            return jsonify({
                "error": "Invalid website address."
            }), 400

        # Allow only standard web ports
        if parsed.port not in (None, 80, 443):
            return jsonify({
                "error": "This website port is not allowed."
            }), 400

        # Security: Block private and non-public IP addresses
        try:
            addresses = socket.getaddrinfo(
                hostname,
                None,
                type=socket.SOCK_STREAM
            )

            if not addresses:
                return jsonify({
                    "error": "Unable to verify website address."
                }), 400

            for address in addresses:
                ip = ipaddress.ip_address(address[4][0])

                if not ip.is_global:
                    return jsonify({
                        "error": "This website address is not allowed."
                    }), 400

        except (socket.gaierror, ValueError):
            return jsonify({
                "error": "Unable to verify website address."
            }), 400

        # Fetch webpage
        response = requests.get(
            url,
            timeout=10,
            headers={"User-Agent": "FormEase/1.0"},
            allow_redirects=False,
            stream=True
        )

        if response.status_code in [301, 302, 303, 307, 308]:
            response.close()
            return jsonify({
                "error": "Redirected websites are not supported yet."
            }), 400

        if response.status_code != 200:
            response.close()
            return jsonify({
                "error": "Unable to access this webpage."
            }), 400

        if "text/html" not in response.headers.get("Content-Type", ""):
            response.close()
            return jsonify({
                "error": "This link does not contain an HTML webpage."
            }), 400

        # Limit webpage size
        content = bytearray()

        for chunk in response.iter_content(chunk_size=8192):
            content.extend(chunk)

            if len(content) > 1_000_000:
                response.close()
                return jsonify({
                    "error": "Webpage is too large to process."
                }), 400

        response.close()
        content = bytes(content)

        # Extract webpage text
        soup = BeautifulSoup(content, "html.parser")

        title = (
            soup.title.get_text(strip=True)
            if soup.title else "Untitled Page"
        )

        for element in soup(["script", "style", "nav", "footer", "header"]):
            element.decompose()

        extracted_text = soup.get_text(
            separator=" ",
            strip=True
        )

        return jsonify({
            "title": title,
            "text": extracted_text[:10000]
        })

    except Exception:
        return jsonify({
            "error": "Unable to process this link. Please check the URL."
        }), 400

@app.route("/upload-pdf", methods=["POST"])
def upload_pdf():

    if "pdf" not in request.files:
        return jsonify({"error": "Please select a PDF file."}), 400

    file = request.files["pdf"]

    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    filename = secure_filename(file.filename)

    if not filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are allowed."}), 400

    try:
        pdf_data = file.read(5 * 1024 * 1024 + 1)

        if len(pdf_data) > 5 * 1024 * 1024:
            return jsonify({"error": "PDF must be smaller than 5 MB."}), 400

        if not pdf_data.startswith(b"%PDF-"):
            return jsonify({"error": "Invalid PDF file."}), 400

        document = fitz.open(stream=pdf_data, filetype="pdf")

        if document.page_count > 30:
            document.close()
            return jsonify({"error": "PDF must have 30 pages or fewer."}), 400

        extracted_text = ""

        for page in document:
            extracted_text += page.get_text() + "\n"

        document.close()

        if not extracted_text.strip():
            return jsonify({
                "error": "No readable text found. This PDF may be scanned."
            }), 400

        simplified_data = simplify_form_text(extracted_text)

        return jsonify({
            "filename": filename,
            "text": extracted_text[:10000],
            "message": "PDF simplified successfully!",

            "important_information": simplified_data["important_information"],

            "required_documents": simplified_data["required_documents"],

            "simple_explanations": simplified_data["simple_explanations"],

            "checklist": simplified_data["checklist"]
        })

    except Exception:
        return jsonify({"error": "Unable to read this PDF."}), 400

@app.route("/upload-image", methods=["POST"])
def upload_image():

    if "image" not in request.files:
        return jsonify({"error": "Please select an image."}), 400

    file = request.files["image"]

    if file.filename == "":
        return jsonify({"error": "No image selected."}), 400

    filename = secure_filename(file.filename)

    allowed_extensions = [".png", ".jpg", ".jpeg", ".webp"]
    if not filename:
        return jsonify({"error": "Invalid filename."}), 400

    if not any(filename.lower().endswith(ext) for ext in allowed_extensions):
        return jsonify({"error": "Only PNG, JPG, JPEG and WEBP images are allowed."}), 400

    try:
        image_data = file.read(5 * 1024 * 1024 + 1)

        if len(image_data) > 5 * 1024 * 1024:
            return jsonify({"error": "Image must be smaller than 5 MB."}), 400

        # Security: Prevent extremely large image dimensions
        Image.MAX_IMAGE_PIXELS = 20_000_000

        image = Image.open(BytesIO(image_data))
        image.verify()

        image = Image.open(BytesIO(image_data))
        image = image.convert("RGB")

        extracted_text = pytesseract.image_to_string(
            image,
            timeout=20
        )
        # Fix OCR bullet symbol errors
        extracted_text = extracted_text.replace("¢", "•")
        extracted_text = "\n".join(
            line.strip() for line in extracted_text.splitlines() if line.strip()
        )

        if not extracted_text.strip():
            return jsonify({"error": "No readable text found in this image."}), 400

        simplified_data = simplify_form_text(extracted_text)

        return jsonify({
            "filename": filename,
            "text": extracted_text[:10000],
            "message": "Screenshot text extracted successfully!",
            "important_information": simplified_data["important_information"],
            "required_documents": simplified_data["required_documents"],
            "simple_explanations": simplified_data["simple_explanations"],
            "checklist": simplified_data["checklist"]
        })

    except Exception:
        return jsonify({"error": "Unable to process this image. Please try another image."}), 400



if __name__ == "__main__":
    app.run(debug=False)
